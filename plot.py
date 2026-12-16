"""Print an SVG sensitivity plot built from the exact audit calculation."""
from audit import detect


def plot():
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 490" role="img" aria-label="Probability of detecting at least one defect when sampling from 95 accepted changes">',
             '<rect width="900" height="490" rx="18" fill="#112f3d"/>',
             '<g fill="#f8f4e8" font-family="system-ui,sans-serif">',
             '<text x="42" y="43" font-size="15" fill="#91dace" letter-spacing="3">REVIEW EVIDENCE LAB    /    01</text>',
             '<text x="40" y="84" font-size="30" font-weight="700">What can a random audit catch?</text>',
             '<text x="42" y="116" font-size="16">Chance of finding ≥ 1 defect among 95 accepted changes</text>']
    for percent in (0, 25, 50, 75, 100):
        y = 414 - percent * 2.6
        parts.append(f'<path stroke="#3c5862" d="M90 {y}h665"/>')
        parts.append(f'<text text-anchor="end" x="78" y="{y+5}" font-size="14">{percent}%</text>')
    for k in (0, 10, 25, 50, 74, 95):
        parts.append(f'<text x="{90+7*k}" y="440" text-anchor="middle" font-size="15">{k}</text>')
    for count, color in [(1, "#9ac7ea"), (2, "#ffc286"), (5, "#72d6c0"), (10, "#ecabdf")]:
        points = " ".join(f"{90+k*7},{414-float(detect(95,count,k))*260:.2f}" for k in range(96))
        parts.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="3"/>')
        y = {1: 188, 2: 226, 5: 264, 10: 302}[count]
        parts.append(f'<text x="783" y="{y}" fill="{color}" font-size="15">{count} defect{"s" if count>1 else ""}</text>')
    for k, label in [(10,"20.04%"),(74,"≥ 95%")]:
        x, y = 90 + 7*k, 414 - float(detect(95,2,k)) * 260
        parts.append(f'<path d="M{x} {y}V414" stroke="#ffc286" stroke-dasharray="4 5"/>')
        parts.append(f'<circle cx="{x}" cy="{y}" r="6" fill="#ffc286" stroke="#112f3d" stroke-width="2"/>')
        parts.append(f'<text x="{x+11}" y="{y+20}" fill="#ffc286" font-weight="bold" font-size="15">{label}</text>')
    parts.append('<text x="422" y="473" text-anchor="middle" font-size="16">Changes reviewed without replacement</text></g></svg>')
    return "\n".join(parts)


if __name__ == "__main__":
    print(plot())
