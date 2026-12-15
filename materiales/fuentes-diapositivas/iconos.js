// Genera los iconos (PNG blancos de 256 px) de assets/ a partir de react-icons.
const React = require('react'), RD = require('react-dom/server'), sharp = require('sharp'), fa = require('react-icons/fa');
const list = {
  key: fa.FaKey, code: fa.FaCode, db: fa.FaDatabase, check: fa.FaCheck, warn: fa.FaExclamationTriangle,
  cog: fa.FaCog, cogs: fa.FaCogs, lock: fa.FaLock, clock: fa.FaClock, play: fa.FaPlay, search: fa.FaSearch,
  file: fa.FaFileAlt, github: fa.FaGithub, ban: fa.FaBan, globe: fa.FaGlobe, list: fa.FaListUl, layer: fa.FaLayerGroup,
  sitemap: fa.FaSitemap, target: fa.FaBullseye, brain: fa.FaBrain, comments: fa.FaComments, coins: fa.FaCoins, cloud: fa.FaCloud,
  server: fa.FaServer, sliders: fa.FaSlidersH, quote: fa.FaQuoteRight, robot: fa.FaRobot, chart: fa.FaChartBar,
  puzzle: fa.FaPuzzlePiece, eye: fa.FaEye, flask: fa.FaFlask, users: fa.FaUsers, tachometer: fa.FaTachometerAlt,
  map: fa.FaMapMarkedAlt, cut: fa.FaCut, upload: fa.FaUpload, terminal: fa.FaTerminal, tag: fa.FaTag,
  sync: fa.FaSyncAlt, share: fa.FaShareAlt, laptop: fa.FaLaptopCode, filesig: fa.FaFileSignature,
};
(async () => {
  for (const [n, c] of Object.entries(list)) {
    const svg = RD.renderToStaticMarkup(React.createElement(c, { color: '#FFFFFF', size: 256 }));
    await sharp(Buffer.from(svg), { density: 300 }).resize(256, 256, { fit: 'contain', background: { r: 0, g: 0, b: 0, alpha: 0 } }).png().toFile('assets/' + n + '.png');
  }
  console.log(Object.keys(list).length, 'iconos');
})();
