from flask import current_app


class SimulatedEmailSender:
    def send_password_reset(self, _recipient, _reset_url):
        current_app.logger.warning(
            "Remetente de e-mail simulado: a redefinição não foi entregue."
        )
