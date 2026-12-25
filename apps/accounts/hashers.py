from django.contrib.auth.hashers import PBKDF2PasswordHasher


class OTPHasher(PBKDF2PasswordHasher):
    """Hasher for short-lived OTPs. Iterations stay far below password hashing."""

    algorithm = "pbkdf2_otp_sha256"
    iterations = 1_200
