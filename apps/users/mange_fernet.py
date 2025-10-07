import os
import sys
from cryptography.fernet import Fernet
from django.conf import settings


class ManageFernet(object):
    """
    https://cryptography.io/en/latest/fernet/
    """

    def encrypt(self, uid, key):
        """
        encrypt code
        :param uid:
        :param key:
        :return:
        """
        code = ''
        try:
            text = (str(key) + ' : ' + str(uid)).encode('utf-8')
            #key = Fernet.generate_key()
            f = Fernet(str(settings.FERNET_KEY))
            code = f.encrypt(text)
        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
        return code

    def decrypt(self, code):
        """
        decrypt code
        :param code:
        :return uid, key:
        """
        uid, key = '', ''
        try:
            f = Fernet(str(settings.FERNET_KEY))
            decrypted = f.decrypt(code)
            decrypted = decrypted.decode('utf-8')
            data = decrypted.split(' : ')
            if data[1]:
                uid = data[1]
            if data[0]:
                key = data[0]
        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
        return uid, key