"""Says which frames something happens in, with neighbours taken together: 3-7, 12."""


def told(frames):
    result = []
    for frame in sorted(frames):
        if result and frame == result[-1][1] + 1:
            result[-1][1] = frame
        else:
            result.append([frame, frame])
    return ", ".join(f"{first}-{last}" if last > first else str(first) for first, last in result)
