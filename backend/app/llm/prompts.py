def generation_prompt(task: str, language: str) -> list[dict[str, str]]:
    return [
        {
            "role": "system",
            "content": (
                f"Write a complete {language} solution for the user's task. "
                "Return only source code without Markdown fences or explanations."
            ),
        },
        {"role": "user", "content": task},
    ]
