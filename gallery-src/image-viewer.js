// Shared by the standalone SVG gallery and the website. Each dialog owns its zoom state.
function setupImageViewer(modal) {
  const part = name => modal.querySelector('[data-view-' + name + ']')
  const stage = part('stage'), tools = part('tools'), output = part('output')
  const presets = [...tools.querySelectorAll('[data-view-width]')]
  const widths = presets.map(button => Number(button.dataset.viewWidth))
  let photo, card, mode, pinch

  function resize(value, x = stage.clientWidth / 2, y = stage.clientHeight / 2) {
    if (!modal.open || !photo?.naturalWidth) return
    const original = photo.naturalWidth
    const byHeight = stage.clientHeight * original / photo.naturalHeight
    // Keep the enlarged image wider than its card, including in landscape.
    const fit = Math.floor(Math.min(stage.clientWidth, Math.max(card.getBoundingClientRect().width + 24, byHeight)))
    const min = Math.min(fit, original, ...widths), max = Math.max(fit, original, ...widths) * 3
    const target = value === 'fit' ? fit : value === 'original' ? original : value
    const width = Math.round(Math.max(min, Math.min(max, target)))

    // Anchor the zoom to the pinch midpoint, or to the visible center for buttons.
    const r = photo.getBoundingClientRect(), area = stage.getBoundingClientRect()
    const fx = r.width ? (area.left + x - r.left) / r.width : 0
    const fy = r.height ? (area.top + y - r.top) / r.height : 0
    mode = typeof value === 'string' ? value : width
    photo.style.width = width + 'px'
    stage.scrollLeft = fx * photo.width - x
    stage.scrollTop = fy * photo.height - y
    output.textContent = width + ' px'
    part('smaller').disabled = width <= min
    part('larger').disabled = width >= max
    part('fit').setAttribute('aria-pressed', mode === 'fit')
    part('original').setAttribute('aria-pressed', mode === 'original')
    presets.forEach((button,i) => button.setAttribute('aria-pressed', mode === widths[i]))
  }

  part('close').onclick = () => modal.close()
  part('fit').onclick = () => resize('fit')
  part('original').onclick = () => resize('original')
  part('larger').onclick = () => resize(photo.width * 1.35)
  part('smaller').onclick = () => resize(photo.width / 1.35)
  presets.forEach((button,i) => button.onclick = () => resize(widths[i]))
  window.addEventListener('resize', () => resize(mode))

  function distance([a,b]) {
    return Math.hypot(b.clientX - a.clientX, b.clientY - a.clientY)
  }
  stage.addEventListener('touchstart', e => {
    pinch = photo?.naturalWidth && e.touches.length === 2
      ? {width:photo.width, distance:distance(e.touches)} : null
  }, {passive:true})
  stage.addEventListener('touchmove', e => {
    if (!pinch?.distance || e.touches.length !== 2) return
    e.preventDefault()
    const [a,b] = e.touches, r = stage.getBoundingClientRect()
    resize(pinch.width * distance(e.touches) / pinch.distance,
           (a.clientX+b.clientX)/2-r.left, (a.clientY+b.clientY)/2-r.top)
  }, {passive:false})
  modal.addEventListener('close', () => {
    if (modal.open) return
    card = photo = pinch = null
    stage.replaceChildren()
  })

  return (source, title) => {
    part('title').textContent = title
    card = source
    mode = 'fit'
    pinch = null
    output.textContent = ''
    tools.hidden = false
    // Avoid copying the thumbnail's lazy loading, fixed dimensions or CSS classes.
    const image = new Image()
    photo = image
    image.alt = source.alt
    image.onload = () => {
      if (photo !== image || !modal.open) return
      resize('fit')
      stage.scrollTo(0, 0)
    }
    image.onerror = () => {
      if (photo !== image || !modal.open) return
      const error = document.createElement('p')
      error.textContent = '图片加载失败，请检查样图文件。'
      stage.replaceChildren(error)
      tools.hidden = true
      photo = null
    }
    stage.replaceChildren(image)
    if (!modal.open) modal.showModal()
    image.src = source.dataset.viewSrc || source.src
  }
}
