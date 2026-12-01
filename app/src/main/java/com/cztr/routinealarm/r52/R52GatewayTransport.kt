package com.cztr.routinealarm.r52

import org.json.JSONObject
import java.io.BufferedReader
import java.io.InputStreamReader
import java.net.HttpURLConnection
import java.net.URL

fun interface R52PairingCodeProvider { fun pairingCode(): String }

/** Exchanges a locally stored pairing code for a short-lived, device-bound gateway token. */
class R52GatewaySessionCredentialProvider(
    private val gatewayBaseUrl: String,
    private val pairingCodeProvider: R52PairingCodeProvider,
    private val deviceId: String,
    private val connectTimeoutMs: Int = 10000,
    private val readTimeoutMs: Int = 15000
) : R52ModelCredentialProvider {
    @Volatile private var cachedToken: String? = null
    @Volatile private var expiresAtMs: Long = 0L
    private val lock = Any()

    init {
        require(URL(gatewayBaseUrl).let { it.protocol == "https" && it.host == R52RuntimeSettings.GATEWAY_HOST && it.path.trimEnd('/').isEmpty() }) { "The model gateway host is not trusted." }
        require(deviceId.matches(Regex("[A-Za-z0-9._:-]{8,128}")))
    }

    override fun token(): String {
        cachedToken?.takeIf { expiresAtMs - System.currentTimeMillis() > 60_000L }?.let { return it }
        synchronized(lock) {
            cachedToken?.takeIf { expiresAtMs - System.currentTimeMillis() > 60_000L }?.let { return it }
            val pairingCode = pairingCodeProvider.pairingCode().trim()
            require(pairingCode.length >= 24) { "R52 device pairing is not configured." }
            val connection = URL(gatewayBaseUrl.trimEnd('/') + "/v1/r52/session")
                .openConnection() as HttpURLConnection
            try {
                connection.requestMethod = "POST"
                connection.connectTimeout = connectTimeoutMs
                connection.readTimeout = readTimeoutMs
                connection.doOutput = true
                connection.setRequestProperty("Content-Type", "application/json")
                connection.setRequestProperty("Accept", "application/json")
                val body = JSONObject().put("pairing_code", pairingCode).put("device_id", deviceId)
                connection.outputStream.use { it.write(body.toString().toByteArray(Charsets.UTF_8)) }
                val status = connection.responseCode
                val stream = if (status in 200..299) connection.inputStream else connection.errorStream
                val response = stream?.use {
                    BufferedReader(InputStreamReader(it, Charsets.UTF_8)).readText()
                }.orEmpty()
                check(status in 200..299) { "R52 gateway session request failed (HTTP $status)." }
                val json = JSONObject(response)
                val token = json.getString("access_token")
                val ttlSeconds = json.getLong("expires_in").coerceIn(60L, 900L)
                cachedToken = token
                expiresAtMs = System.currentTimeMillis() + ttlSeconds * 1000L
                return token
            } finally {
                connection.disconnect()
            }
        }
    }
}

/** Sends Responses API requests only through the authenticated R52 gateway. */
class R52GatewayResponsesTransport(
    private val gatewayBaseUrl: String,
    private val credentials: R52ModelCredentialProvider,
    private val connectTimeoutMs: Int = 10000,
    private val readTimeoutMs: Int = 60000
) : R52ResponsesTransport {
    init { require(URL(gatewayBaseUrl).let { it.protocol == "https" && it.host == R52RuntimeSettings.GATEWAY_HOST && it.path.trimEnd('/').isEmpty() }) { "The model gateway host is not trusted." } }

    override fun createResponse(request: JSONObject): JSONObject {
        require(request.optBoolean("store", true).not()) { "Responses storage must remain disabled." }
        require(!request.has("tools")) { "Provider-side tool execution is disabled; use the local tool registry." }
        val connection = URL(gatewayBaseUrl.trimEnd('/') + "/v1/r52/responses")
            .openConnection() as HttpURLConnection
        try {
            connection.requestMethod = "POST"
            connection.connectTimeout = connectTimeoutMs
            connection.readTimeout = readTimeoutMs
            connection.doOutput = true
            connection.setRequestProperty("Authorization", "Bearer " + credentials.token())
            connection.setRequestProperty("Content-Type", "application/json")
            connection.setRequestProperty("Accept", "application/json")
            connection.outputStream.use { it.write(request.toString().toByteArray(Charsets.UTF_8)) }
            val status = connection.responseCode
            val stream = if (status in 200..299) connection.inputStream else connection.errorStream
            val response = stream?.use {
                BufferedReader(InputStreamReader(it, Charsets.UTF_8)).readText()
            }.orEmpty()
            check(status in 200..299) { "R52 model gateway request failed (HTTP $status)." }
            return JSONObject(response)
        } finally {
            connection.disconnect()
        }
    }
}
