from openai import OpenAI, OpenAIError

# ---- Settings ------------------------------------------------------------------
AI_PROVIDER = "groq"            
AI_SETTINGS = {
    "groq":   {"base_url": "https://api.groq.com/openai/v1", "model": "openai/gpt-oss-120b"},
    "openai": {"base_url": None,                              "model": "gpt-4o-mini"},
}

# setting up the prompt for the AI
SYSTEM_PROMPT = (
    "You are a careful COVID-19 data assistant inside a small app."
    "Only answer questions related to COVID-19 statistics and trends, "
    "the application's dataset, and statistical concepts. "
    "If a question could reasonably relate to the COVID-19 data, answer it."
    "Use the provided dataset summary when answering questions about "
    "specific figures or trends. Do not invent statistics or data. "
    "If the required information is not available, explain this clearly. "
    "Give clear and helpful explanations with enough detail to answer "
    "the user's question."
    )


def build_data_summary(df, sample_rows=5):
    """Turn a DataFrame into a short piece of text the AI can read.

    We send a SUMMARY, not the whole table: it is cheaper and faster,
    and it keeps the rest of your data private.
    """

    # size and column names
    lines = [f"The dataset has {len(df)} rows and these columns: {', '.join(df.columns)}."]

    # basic statistics for the numeric columns
    numbers = df.select_dtypes("number").drop(columns=["row_id"], errors="ignore")
    if not numbers.empty:
        lines.append("Numeric columns (count, mean, min, max):")
        lines.append(numbers.describe().loc[["count", "mean", "min", "max"]].round(2).to_string())

    # for text columns with few distinct values, show how many rows each value has
    for column in df.select_dtypes(exclude="number").columns:
        if 1 < df[column].nunique() <= 20:                       # a short list of categories
            counts = df[column].value_counts().head(10)
            lines.append(f"Rows per {column}: " + ", ".join(f"{k}: {v}" for k, v in counts.items()))

    lines.append(f"First {sample_rows} rows:")
    lines.append(df.head(sample_rows).to_string(index=False))
    return "\n".join(lines)


def make_client(api_key):
    """Create the AI client for the provider chosen above."""
    settings = AI_SETTINGS[AI_PROVIDER]
    return OpenAI(api_key=api_key, base_url=settings["base_url"])


def ask_ai(question, df, api_key=None, history=None, client=None):
    """Ask one question about the data. Returns the answer as text.

    history: the earlier chat, a list of {"role": ..., "content": ...} dictionaries.
    client:  can be passed in for testing, so no real network call is made.
    """
    if client is None:
        if not api_key:
            return "No API key found. See the Ask AI page for how to add one."
        client = make_client(api_key)

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "system", "content": build_data_summary(df)},
    ]
    messages += history or []
    messages.append({"role": "user", "content": question})

    try:
        response = client.chat.completions.create(
            model=AI_SETTINGS[AI_PROVIDER]["model"],
            messages=messages,
            temperature=0.2,
        )
    except OpenAIError as error:
        return f"The AI service returned an error: {error}"
    return response.choices[0].message.content
