from app_model.users import update_email, change_password

class UserManager:
    """Manages account details and password changes for the profile."""

    def __init__(self, conn):
        """Initialises the manager with a database connection."""
        self.conn = conn

    def update_email(self, username, new_email):
        """Updates the user's email address."""
        return update_email(self.conn, username, new_email)

    def change_password(self, username, current_password, new_password):
        """Changes the password after verifying the current one."""
        return change_password(self.conn, username, current_password, new_password)