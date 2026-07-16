"""Custom exception classes."""


class AppException(Exception):
    def __init__(self, status_code: int, msg: str):
        self.status_code = status_code
        self.msg = msg
        self.code = status_code


class NotFoundException(AppException):
    def __init__(self, msg: str = "not found"):
        super().__init__(404, msg)


class UnauthorizedException(AppException):
    def __init__(self, msg: str = "unauthorized"):
        super().__init__(401, msg)


class ForbiddenException(AppException):
    def __init__(self, msg: str = "forbidden"):
        super().__init__(403, msg)


class BadRequestException(AppException):
    def __init__(self, msg: str = "bad request"):
        super().__init__(400, msg)


class ConflictException(AppException):
    def __init__(self, msg: str = "conflict"):
        super().__init__(409, msg)


class RateLimitException(AppException):
    def __init__(self, msg: str = "rate limit exceeded"):
        super().__init__(429, msg)

