import os
import sys
from cryptography.fernet import Fernet
from django.conf import settings

class ManageFernet:
    """
    Handles encryption and decryption using Fernet symmetric encryption.
    https://cryptography.io/en/latest/fernet/
    """

    def __init__(self):
        # Ensure key is bytes (Fernet expects a base64-encoded bytes key)
        self.fernet = Fernet(settings.FERNET_KEY if isinstance(settings.FERNET_KEY, bytes) else settings.FERNET_KEY.encode())

    def encrypt(self, *args) -> str:
        """
        Encrypts any number of arguments as a single string, joined by ' : '.
        :param args: any number of strings or values to encrypt
        :return: encrypted string (base64-encoded)
        """
        try:
            text = " : ".join(str(arg) for arg in args)
            return self.fernet.encrypt(text.encode("utf-8")).decode("utf-8")
        except Exception as e:
            self._log_exception("encrypt", e)
            return ""

    def decrypt(self, encrypted_text: str) -> list:
        """
        Decrypts an encrypted string and returns a list of original values split by ' : '.
        :param encrypted_text: base64-encoded encrypted string
        :return: list of decrypted values
        """
        try:
            if isinstance(encrypted_text, bytes):
                encrypted_bytes = encrypted_text
            else:
                encrypted_bytes = encrypted_text.encode("utf-8")
            decrypted = self.fernet.decrypt(encrypted_bytes).decode("utf-8")
            return decrypted.split(" : ")
        except Exception as e:
            self._log_exception("decrypt", e)
            return []

    def _log_exception(self, method_name, exception):
        exc_type, exc_obj, exc_tb = sys.exc_info()
        fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
        print(f"[ManageFernet:{method_name}] Exception in {fname} at line {exc_tb.tb_lineno}: {exception}") 

fernet = ManageFernet()