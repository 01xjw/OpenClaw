def count_words(text):
    return len(text.split())


def wpm(text, seconds):
    return count_words(text) * 60 / seconds if seconds > 0 else 0.0


def accuracy(typed, target):
    if not target:
        return 0.0 if typed else 100.0
    return 100 * sum(a == b for a, b in zip(typed, target)) / len(target)


def summarize(typed, target, seconds):
    return (f"words={count_words(typed)} wpm={round(wpm(typed, seconds))} "
            f"acc={round(accuracy(typed, target))}")
