from rest_framework.exceptions import APIException




class CustomAPIException(APIException):
    def __init__(self, detail="Something went wrong", status_code=400, code=None, extra=None):
        self.status_code = status_code
        self.default_code = code or "bad_request"
        self.detail = {"message": detail}
        if extra:
            self.detail.update(extra)
