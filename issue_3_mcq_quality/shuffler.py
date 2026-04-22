import random

def shuffle_options(questions: list[dict]) -> list[dict]:
    """
    Takes the generated questions JSON array from LLM, 
    shuffles the options to prevent positional bias, 
    and recalculates the correctOptionIndex.
    """
    for q in questions:
        options = q.get("options", [])
        # Only shuffle multiple-choice (4 options) not yes/no
        if len(options) == 4 and "correctOptionIndex" in q:
            correct_idx = q["correctOptionIndex"]
            # Handle out of bounds just in case LLM hallucinates
            if 0 <= correct_idx < 4:
                correct_text = options[correct_idx]
                
                # Shuffle
                shuffled = options.copy()
                random.shuffle(shuffled)
                
                # Recalculate
                q["options"] = shuffled
                q["correctOptionIndex"] = shuffled.index(correct_text)
                
    return questions
