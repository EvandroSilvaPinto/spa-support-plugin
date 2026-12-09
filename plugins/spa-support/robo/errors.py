class RoboError(Exception):
    def __init__(self, message, code='impedimento'):
        super().__init__(message)
        self.code = code
