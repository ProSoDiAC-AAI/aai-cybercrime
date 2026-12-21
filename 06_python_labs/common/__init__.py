"""Shared helpers for the 'Agentic AI for Cyber Security and Cybercrime Investigation' labs."""

def inr(n):
    """Indian digit grouping: 485000 -> '4,85,000'."""
    s = str(int(n)); neg = s.startswith("-"); s = s.lstrip("-")
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2: parts.insert(0, head[-2:]); head = head[:-2]
        if head: parts.insert(0, head)
        s = ",".join(parts) + "," + tail
    return ("-" if neg else "") + s
