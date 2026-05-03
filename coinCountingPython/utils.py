def pixels_to_mm(pixels, scale):
    return pixels / scale


def contour_to_diameter(contour, scale):
    x, y, w, h = contour['bbox']
    diameter_pixels = (w + h) / 2
    diameter_mm = diameter_pixels / scale
    return diameter_mm


def contour_to_area_mm2(contour, scale):
    return contour['area'] / (scale ** 2)