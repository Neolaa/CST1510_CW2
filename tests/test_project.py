import pandas as pd

from app_model.ai import ask_ai, build_data_summary
from app_model.db import connect_database
from app_model.records import add_record, count_records, delete_record, get_all_records, search_records, update_record
from app_model.schema import create_user_table
from app_model.users import get_user, login_user, register_user


def make_db(tmp_path):
    """A fresh, empty database in a temporary folder for each test."""
    conn = connect_database(tmp_path / "test.db")
    create_user_table(conn)
    return conn


def make_records(tmp_path):
    """A fresh database with a small records table."""
    conn = make_db(tmp_path)
    pd.DataFrame({"name": ["a", "b"], "score": [1.0, 2.0]}).to_sql("records", conn, index=False)
    return conn


# ---- users ---------------------------------------------------------------------

def test_register_then_login(tmp_path):
    """A user who just registered can log in with the same password."""
    conn = make_db(tmp_path)
    assert register_user(conn, "anna", "longenough1", "anna@gmail.com")[0] is True
    assert login_user(conn, "anna", "longenough1")[0] is True


def test_wrong_password_is_refused(tmp_path):
    """Logging in with the wrong password fails."""
    conn = make_db(tmp_path)
    register_user(conn, "anna", "longenough1", "anna@gmail.com")
    assert login_user(conn, "anna", "not-the-password")[0] is False


def test_duplicate_username_is_refused(tmp_path):
    """The same username cannot be registered twice."""
    conn = make_db(tmp_path)
    register_user(conn, "anna", "longenough1", "anna@gmail.com")
    assert register_user(conn, "ANNA", "longenough1", "anna@gmail.com")[0] is False


def test_password_is_not_stored_as_plain_text(tmp_path):
    """The database keeps a hash of the password, never the password itself."""
    conn = make_db(tmp_path)
    register_user(conn, "anna", "longenough1", "anna@gmail.com")
    assert "longenough1" not in get_user(conn, "anna")[2]

def test_empty_username_is_refused(tmp_path):
    """Registering with an empty username fails."""
    conn = make_db(tmp_path)

    result = register_user(
        conn, "", "longenough1", "anna@gmail.com"
    )

    assert result[0] is False


# ---- data ----------------------------------------------------------------------

def test_add_update_delete(tmp_path):
    """Adding, changing and deleting a row each work"""
    conn = make_records(tmp_path)
    add_record(conn, {"name": "c", "score": 3.0})
    assert count_records(conn) == 3
    update_record(conn, 1, "score", 9.0)
    assert get_all_records(conn).iloc[0]["score"] == 9.0
    delete_record(conn, 1)
    assert count_records(conn) == 2


def test_search_finds_a_known_row(tmp_path):
    """Searching the name column for "a" finds exactly one row."""
    conn = make_records(tmp_path)
    assert len(search_records(conn, "name", "a")) == 1


def test_unknown_column_is_blocked(tmp_path):
    """A column name that does not exist is refused with an error."""
    conn = make_records(tmp_path)
    try:
        search_records(conn, "score; DROP TABLE records", "x")
        assert False, "should have raised an error"
    except ValueError:
        pass


# ---- AI (no network: a fake client stands in) -----------------------------------

class FakeClient:
    """Pretends to be the AI client and remembers what it was sent."""

    def __init__(self):
        self.sent = None
        self.chat = self
        self.completions = self

    def create(self, **kwargs):
        self.sent = kwargs["messages"]
        message = type("Message", (), {"content": "fake answer"})()
        choice = type("Choice", (), {"message": message})()
        return type("Response", (), {"choices": [choice]})()


def test_summary_mentions_rows_and_columns():
    """The data summary includes the number of rows and the column names."""
    text = build_data_summary(pd.DataFrame({"x": [1, 2, 3]}))
    assert "3 rows" in text and "x" in text


def test_summary_counts_the_categories():
    """The data summary shows how many rows each category has"""
    text = build_data_summary(pd.DataFrame({"kind": ["cat", "cat", "dog"]}))
    assert "cat: 2" in text and "dog: 1" in text


def test_ask_ai_sends_the_question_and_returns_the_answer():
    """The question is sent to the AI as the last message and the AI's answer is returned."""
    client = FakeClient()
    answer = ask_ai("How many rows?", pd.DataFrame({"x": [1, 2]}), client=client)
    assert answer == "fake answer"
    assert client.sent[-1] == {"role": "user", "content": "How many rows?"}


def test_ask_ai_without_a_key_does_not_crash():
    assert "No API key" in ask_ai("hi", pd.DataFrame({"x": [1]}))