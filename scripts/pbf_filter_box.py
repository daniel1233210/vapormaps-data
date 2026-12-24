def box(c, b):
    if isinstance(c[0], (int, float)):
        b[0] = min(b[0], c[0]); b[1] = min(b[1], c[1]); b[2] = max(b[2], c[0]); b[3] = max(b[3], c[1])
    else:
        for x in c: box(x, b)
def ref(i):
    k, n = i[0], int(i[1:])
    if k == "a": return ("relation/%d" % ((n - 1) // 2)) if n % 2 else ("way/%d" % (n // 2))
    return {"n": "node", "w": "way", "r": "relation"}[k] + "/%d" % n
