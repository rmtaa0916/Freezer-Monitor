"""Conservative projective registration using the enrolled sparse anchors."""

import numpy as np

from panel_alignment import CENTER, GRIDS, HEIGHT, WIDTH, plane, reference_parts

SCORE_MIN = .83
ANCHOR_MIN = .72
MARGIN_MIN = .035
NORMALIZER = 160.


def project(points, matrix):
    xy = (points - CENTER) / NORMALIZER
    homogeneous = np.column_stack((xy, np.ones(len(xy)))) @ matrix.T
    return CENTER + NORMALIZER * homogeneous[:, :2] / homogeneous[:, 2:]


def fit_projective(source, target):
    x, y = ((source - CENTER) / NORMALIZER).T
    u, v = ((target - CENTER) / NORMALIZER).T
    ones, zeros = np.ones_like(x), np.zeros_like(x)
    rows = np.concatenate((
        np.column_stack((x, y, ones, zeros, zeros, zeros, -u*x, -u*y)),
        np.column_stack((zeros, zeros, zeros, x, y, ones, -v*x, -v*y)),
    ))
    fit, _, rank, _ = np.linalg.lstsq(rows, np.r_[u, v], rcond=None)
    if rank != 8 or not np.isfinite(fit).all():
        return None
    return np.r_[fit, 1.].reshape(3, 3)


def tile_match(value_fft, square_fft, grid, template):
    """Find a unique integer translation for one small patch of an anchor."""
    relative = (grid - grid[0]).astype(int)
    width, height = relative[-1] + 1
    shape = (HEIGHT - height + 1, WIDTH - width + 1)
    kernel = np.zeros((HEIGHT, WIDTH))
    kernel[relative[:, 1], relative[:, 0]] = 1.
    mask_fft = np.fft.rfft2(kernel).conj()
    total = np.fft.irfft2(value_fft * mask_fft)[:shape[0], :shape[1]]
    square = np.fft.irfft2(square_fft * mask_fft)[:shape[0], :shape[1]]
    variance = square - total ** 2 / len(grid)

    centered = template - template.mean()
    norm = np.linalg.norm(centered)
    if norm < 1e-6:
        return None
    kernel[relative[:, 1], relative[:, 0]] = centered / norm
    weights = np.fft.rfft2(kernel).conj()
    numerator = np.fft.irfft2(value_fft * weights)[:shape[0], :shape[1]]
    scores = np.where(variance >= 25 * len(grid),
                      numerator / np.sqrt(np.maximum(variance, 1.)), -1.)
    y, x = np.unravel_index(scores.argmax(), scores.shape)
    peak = scores[y, x]
    if peak < ANCHOR_MIN:
        return None
    # Ignore neighboring translations within the conventional four-pixel radius.
    dy, dx = np.ogrid[-y:shape[0]-y, -x:shape[1]-x]
    margin = peak - scores[dx*dx + dy*dy >= 16].max()
    if margin < MARGIN_MIN:
        return None
    center = grid.mean(axis=0)
    return center, center + (np.array([x, y]) - grid[0]), margin


def anchor_scores(pixels, matrix, refs):
    scores = []
    for grid, template in zip(GRIDS, refs):
        x, y = project(grid, matrix).T
        ix, iy = np.floor(x).astype(int), np.floor(y).astype(int)
        if np.any((ix < 0) | (ix >= WIDTH-1) | (iy < 0) | (iy >= HEIGHT-1)):
            return None
        fx, fy = x - ix, y - iy
        values = ((1-fy) * ((1-fx)*pixels[iy, ix] + fx*pixels[iy, ix+1])
                  + fy * ((1-fx)*pixels[iy+1, ix] + fx*pixels[iy+1, ix+1]))
        values -= values.mean()
        norm = np.linalg.norm(values)
        if norm < 5 * np.sqrt(len(values)):
            return None
        scores.append(float(values @ template / norm))
    return scores


def locate_perspective(gray, reference, ordinary, display_box):
    if ordinary['status'] != 'ALIGNMENT_FAILED':
        return None
    # Conventional high-scoring ambiguity remains an abstention.
    if ordinary['score'] >= SCORE_MIN and min(ordinary['anchor_scores']) >= ANCHOR_MIN:
        return None

    pixels = plane(gray).astype(float)
    value_fft = np.fft.rfft2(pixels)
    square_fft = np.fft.rfft2(pixels**2)
    refs = reference_parts(reference)
    matches = []
    for grid, template in zip(GRIDS, refs):
        columns = np.count_nonzero(grid[:, 1] == grid[0, 1])
        tiles = np.arange(len(grid)).reshape(-1, columns)
        for rows in np.array_split(tiles, 2, axis=0):
            for cols in np.array_split(rows, 2, axis=1):
                indices = cols.ravel()
                match = tile_match(value_fft, square_fft, grid[indices], template[indices])
                if match is None:
                    return None
                matches.append(match)

    source, target, margins = zip(*matches)
    source, target = np.array(source), np.array(target)
    matrix = fit_projective(source, target)
    if matrix is None:
        return None
    if np.any(np.linalg.norm(project(source, matrix) - target, axis=1) > 1.75):
        return None

    # Bound perspective and scale over the full anchor envelope and crop area.
    all_points = np.concatenate(GRIDS)
    x, y = all_points.min(axis=0)
    x2, y2 = all_points.max(axis=0)
    envelope = np.array(((x, y), (x2, y), (x2, y2), (x, y2)))
    denominator = 1 + ((envelope - CENTER) / NORMALIZER) @ matrix[2, :2]
    if np.any((denominator < .8) | (denominator > 1.2)):
        return None
    dx = project(envelope + (1, 0), matrix) - project(envelope, matrix)
    dy = project(envelope + (0, 1), matrix) - project(envelope, matrix)
    jacobian = np.stack((dx, dy), axis=-1)
    scale = np.linalg.svd(jacobian, compute_uv=False)
    if (np.any((scale < .8) | (scale > 1.2)) or np.any(dx[:, 0] < .8)
            or np.any(np.linalg.det(jacobian) <= 0)):
        return None
    x, y, x2, y2 = display_box
    crop_corners = project(np.array(((x,y), (x2,y), (x2,y2), (x,y2))), matrix)
    if np.any((crop_corners < 0) | (crop_corners > (WIDTH-1, HEIGHT-1))):
        return None

    scores = anchor_scores(pixels, matrix, refs)
    if scores is None or min(scores) < ANCHOR_MIN or np.mean(scores) < SCORE_MIN:
        return None
    return ({'status': 'ALIGNMENT_OK', 'method': 'SPARSE_PERSPECTIVE_FALLBACK',
             'score': round(float(np.mean(scores)), 4),
             'margin': round(float(min(margins)), 4),
             'anchor_scores': [round(v, 4) for v in scores]}, matrix)


def perspective_crop(gray, box, matrix):
    x, y, x2, y2 = box
    points = np.array([(i, j) for j in range(y, y2) for i in range(x, x2)])
    u, v = np.rint(project(points, matrix)).astype(int).T
    if np.any((u < 0) | (u >= WIDTH) | (v < 0) | (v >= HEIGHT)):
        raise ValueError('ALIGNMENT_OUT_OF_FRAME')
    return plane(gray)[v, u].tobytes()
