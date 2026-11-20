import os
import json
import base64
from typing import Dict, Any
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding

# Base64-encoded 256-bit AES key extracted from LPU Touch client (theme.js FormatJSONPS)
AES_KEY_BASE64 = "m0rDSdPyzt+bo/BuTLgmXssN6TSzRPACdahgiCt5SLs="

def encrypt_payload(data_obj: Dict[str, Any]) -> Dict[str, str]:
    """
    Encrypts the login envelope using AES-256-CBC with PKCS7 padding,
    matching the LPU Touch mobile app's FormatJSONPS implementation.
    
    Returns:
        Dict with:
          'v': Base64-encoded 16-byte random IV
          'd': Base64-encoded ciphertext
    """
    key = base64.b64decode(AES_KEY_BASE64)
    iv = os.urandom(16)
    
    envelope = {
        "url": "milkyway",
        "action": "post",
        "data": data_obj,
        "guest": "ums.lovely.university",
        "guestcount": "20.87"
    }
    
    json_bytes = json.dumps(envelope, separators=(",", ":")).encode("utf-8")
    
    padder = padding.PKCS7(128).padder()
    padded_data = padder.update(json_bytes) + padder.finalize()
    
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv))
    encryptor = cipher.encryptor()
    ciphertext = encryptor.update(padded_data) + encryptor.finalize()
    
    return {
        "v": base64.b64encode(iv).decode("utf-8"),
        "d": base64.b64encode(ciphertext).decode("utf-8")
    }
