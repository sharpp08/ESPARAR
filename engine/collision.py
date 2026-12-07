"""AABB collision helpers."""

def aabb_overlap(a, b):
    """a, b are (x, y, w, h) tuples."""
    return (a[0] < b[0] + b[2] and a[0] + a[2] > b[0] and
            a[1] < b[1] + b[3] and a[1] + a[3] > b[1])


def point_in_aabb(x, y, a):
    return a[0] <= x <= a[0] + a[2] and a[1] <= y <= a[1] + a[3]


def rects_overlap(r1, r2):
    """r1, r2 are pygame.Rect."""
    return r1.colliderect(r2)
