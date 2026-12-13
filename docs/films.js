// Inline subtitles sit outside the picture to keep the charts visible on small screens.
for (const film of document.querySelectorAll('.film')) {
  const video = film.querySelector('video');
  const live = film.querySelector('.captions');
  const pick = film.querySelector('select');
  const tracks = Array.from(video.querySelectorAll('track'));
  const full = () => document.fullscreenElement === video || video.webkitDisplayingFullscreen === true;
  const selected = () => tracks.find(t => t.srclang === pick.value);
  function writeCue() {
    const track = selected();
    live.hidden = !track || full() || (video.paused && video.currentTime === 0);
    live.lang = pick.value || 'en';
    const lines = track ? Array.from(track.track.activeCues || [], c => c.text) : [];
    live.textContent = lines.join('\n');
  }
  function switchTrack() {
    for (const track of video.textTracks) {
      const active = track === selected()?.track;
      const mode = active ? (full() ? 'showing' : 'hidden') : 'disabled';
      if (track.mode !== mode) track.mode = mode;
    }
    writeCue();
  }
  for (const element of tracks) {
    if (location.protocol === 'file:') element.src = element.dataset.local;
    element.track.addEventListener('cuechange', writeCue);
    element.addEventListener('load', writeCue);
  }
  video.textTracks.addEventListener('change', () => {
    const shown = Array.from(video.textTracks).find(t => t.mode === 'showing');
    if (shown) {
      const next = tracks.find(t => t.track === shown || t.srclang.split('-')[0] === shown.language.split('-')[0]);
      if (next) pick.value = next.srclang;
    } else if (selected()?.track.mode === 'disabled') pick.value = '';
    if (!full()) switchTrack();
  });
  video.addEventListener('loadedmetadata', switchTrack);
  document.addEventListener('fullscreenchange', switchTrack);
  video.addEventListener('webkitbeginfullscreen', switchTrack);
  video.addEventListener('webkitendfullscreen', switchTrack);
  video.addEventListener('play', () => {
    writeCue();
    for (const other of document.querySelectorAll('.film video')) if (other !== video) other.pause();
  });
  pick.addEventListener('change', switchTrack);
  film.querySelector('.tools').hidden = false;
  for (const button of film.querySelectorAll('[data-frame]')) {
    button.addEventListener('click', () => {
      video.currentTime = Number(button.dataset.frame) / 30;
      video.focus({preventScroll:true});
      video.scrollIntoView({block:'nearest'});
    });
  }
  switchTrack();
}

