// The forms work as ordinary HTTP requests with JavaScript disabled.
const sort = document.querySelector('.sort')
if (sort && sort.requestSubmit) {
  sort.addEventListener('change', () => sort.requestSubmit())
  sort.querySelector('button').hidden = true
}

const editor = document.querySelector('.editor form')
if (editor) {
  const cover = document.querySelector('.proof .jacket')
  const title = document.querySelector('#preview-title')
  const artist = document.querySelector('#preview-artist')
  function preview() {
    const fields = editor.elements
    title.textContent = fields.namedItem('title').value.trim() || 'Untitled'
    artist.textContent = fields.namedItem('artist').value.trim() || 'Unknown artist'
    const choice = editor.querySelector('input[name="cover"]:checked + img')
    if (choice && cover.src !== choice.src) cover.src = choice.src
  }
  editor.addEventListener('input', preview)
  window.addEventListener('pageshow', preview)
  preview()
}
