function blobPath(lobes, depth) {
    let d = "";
    for (let i = 0; i <= 100; i++) {
      const angle = (i / 100) * 2 * Math.PI;
      const r = 70 + depth * Math.sin(lobes * angle);
      const x = 100 + r * Math.cos(angle);
      const y = 100 + r * Math.sin(angle);
      d += (i === 0 ? "M" : "L") + x + " " + y + " ";
    }
    return d + "Z";
  }
  
  const target = document.getElementById("target");
  target.innerHTML = `<path d="${blobPath(5, 10)}" fill="url(#stripes)" stroke="black" stroke-width="2"/>`;