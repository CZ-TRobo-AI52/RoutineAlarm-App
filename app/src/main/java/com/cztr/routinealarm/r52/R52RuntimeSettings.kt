package com.cztr.routinealarm.r52

import android.content.Context
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import java.security.KeyStore
import java.util.UUID
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

/** Stores the device pairing code encrypted with an Android Keystore AES-GCM key. */
class R52RuntimeSettings(context: Context) {
    companion object {
        const val GATEWAY_HOST = "r52-model-gateway-production.up.railway.app"
        const val DEFAULT_GATEWAY_URL = "https://r52-model-gateway-production.up.railway.app"
    }
    private val prefs = context.applicationContext.getSharedPreferences("r52_runtime_settings_v1", Context.MODE_PRIVATE)

    val gatewayBaseUrl: String
        get() = prefs.getString("gateway_base_url", DEFAULT_GATEWAY_URL)?.trim().orEmpty()

    val modelId: String
        get() = prefs.getString("model_id", "gpt-6.2-sol")?.trim().orEmpty()

    val deviceId: String
        get() = prefs.getString("device_id", null) ?: UUID.randomUUID().toString().also {
            prefs.edit().putString("device_id", it).apply()
        }

    fun isConfigured(): Boolean = gatewayBaseUrl.startsWith("https://") &&
        modelId.isNotBlank() && readPairingCode().length >= 24

    fun configure(gatewayUrl: String, model: String, pairingCode: String? = null) {
        val parsedGateway = java.net.URI(gatewayUrl.trim())
        require(parsedGateway.scheme == "https" && parsedGateway.host == GATEWAY_HOST &&
            (parsedGateway.path.isNullOrEmpty() || parsedGateway.path == "/") && parsedGateway.query == null) {
            "Gateway URL must use the pinned R52 Railway HTTPS host."
        }
        require(model.trim().matches(Regex("[A-Za-z0-9._:-]{2,100}"))) { "Invalid model ID." }
        prefs.edit()
            .putString("gateway_base_url", gatewayUrl.trim().trimEnd('/'))
            .putString("model_id", model.trim())
            .apply()
        if (!pairingCode.isNullOrBlank()) {
            require(pairingCode.trim().length >= 24) { "Pairing code must contain at least 24 characters." }
            prefs.edit().putString("pairing_code_enc", encrypt(pairingCode.trim())).apply()
        }
    }

    fun readPairingCode(): String {
        val encrypted = prefs.getString("pairing_code_enc", null) ?: return ""
        return runCatching { decrypt(encrypted) }.getOrElse { "" }
    }

    private fun encrypt(value: String): String {
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.ENCRYPT_MODE, key())
        val encrypted = cipher.doFinal(value.toByteArray(Charsets.UTF_8))
        return Base64.encodeToString(cipher.iv + encrypted, Base64.NO_WRAP)
    }

    private fun decrypt(value: String): String {
        val packed = Base64.decode(value, Base64.NO_WRAP)
        require(packed.size > 12) { "Encrypted pairing value is truncated." }
        val iv = packed.copyOfRange(0, 12)
        val ciphertext = packed.copyOfRange(12, packed.size)
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.DECRYPT_MODE, key(), GCMParameterSpec(128, iv))
        return String(cipher.doFinal(ciphertext), Charsets.UTF_8)
    }

    private fun key(): SecretKey {
        val store = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        val alias = "r52_runtime_pairing_aes_gcm_v1"
        (store.getKey(alias, null) as? SecretKey)?.let { return it }
        val generator = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore")
        generator.init(
            KeyGenParameterSpec.Builder(
                alias,
                KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT
            )
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .setRandomizedEncryptionRequired(true)
                .build()
        )
        return generator.generateKey()
    }
}
