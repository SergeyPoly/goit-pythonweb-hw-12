from email.mime.text import MIMEText
import smtplib
from conf.config import settings
from auth import create_email_token, create_reset_password_token


async def send_email(email: str, username: str, host: str):
    try:
        token_verification = create_email_token({"sub": email})
        link = f"{host}/api/auth/confirmed_email/{token_verification}"

        message = f"""
        <html>
        <body>
            <h3>Привіт, {username}!</h3>
            <p>Для завершення реєстрації перейдіть за посиланням:</p>
            <p><a href="{link}">Підтвердіть email</a></p>
            <p>Дякуємо!</p>
        </body>
        </html>
        """

        msg = MIMEText(message, "html")
        msg["Subject"] = "Підтвердження реєстрації"
        msg["From"] = settings.mail_from
        msg["To"] = email

        with smtplib.SMTP(settings.mail_server, settings.mail_port) as server:
            server.starttls()
            server.login(settings.mail_username, settings.mail_password)
            server.sendmail(settings.mail_from, email, msg.as_string())

    except Exception as e:
        print(f"Помилка відправки email: {e}")


async def send_reset_password_email(email: str, username: str, host: str):
    """
    Надсилає користувачеві посилання для скидання пароля.

    Params
    ------
    email : str
        Адреса отримувача.
    username : str
        Ім'я користувача.
    host : str
        Базовий URL додатка.
    """
    try:
        reset_token = create_reset_password_token({"sub": email})
        link = f"{host}/api/auth/reset_password/{reset_token}"

        message = f"""
        <html>
        <body>
            <h3>Привіт, {username}!</h3>
            <p>Ви запросили <strong>скидання пароля</strong>. Перейдіть за посиланням, щоб встановити новий пароль:</p>
            <p><a href="{link}">Скинути пароль</a></p>
            <p>Посилання дійсне протягом 30 хвилин. Якщо ви не робили цей запит, проігноруйте цей лист.</p>
        </body>
        </html>
        """

        msg = MIMEText(message, "html")
        msg["Subject"] = "Запит на скидання пароля"
        msg["From"] = settings.mail_from
        msg["To"] = email

        with smtplib.SMTP(settings.mail_server, settings.mail_port) as server:
            server.starttls()
            server.login(settings.mail_username, settings.mail_password)
            server.sendmail(settings.mail_from, email, msg.as_string())

    except Exception as e:
        print(f"Помилка відправки email для скидання пароля: {e}")
