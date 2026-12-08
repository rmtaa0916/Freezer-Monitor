export function chooseHotspotPosition({ x, y, width, height, stageWidth, stageHeight, rightSide, hudRects = [], placed = [] }) {
  const options = rightSide
    ? [[x + 16, y - height / 2], [x - width - 16, y - height / 2], [x - width / 2, y + 16], [x - width / 2, y - height - 16]]
    : [[x - width - 16, y - height / 2], [x + 16, y - height / 2], [x - width / 2, y + 16], [x - width / 2, y - height - 16]];
  return options.find(([left, top]) => {
    const box = { left, top, right: left + width, bottom: top + height };
    return left >= 8 && top >= 82 && box.right <= stageWidth - 8 && box.bottom <= stageHeight - 8 &&
      !hudRects.some(hud => box.left < hud.right && box.right > hud.left && box.top < hud.bottom && box.bottom > hud.top) &&
      !placed.some(other => box.left < other.right && box.right > other.left && box.top < other.bottom && box.bottom > other.top);
  }) || null;
}
