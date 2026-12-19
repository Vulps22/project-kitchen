class NotFound(Exception):
    pass


class BadRequest(Exception):
    status = 422


class BadPath(BadRequest):
    status = 400
