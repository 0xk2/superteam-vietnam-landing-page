import { integrations, links } from './config.mjs';

const cards = document.querySelector('#cards');
let scheduleTimeout;

function httpUrl(value) {
  if (!value) return null;
  try {
    const url = new URL(value, window.location.href);
    return ['https:', 'http:'].includes(url.protocol) ? url.href : null;
  } catch {
    return null;
  }
}

function track(event, linkId) {
  const endpoint = httpUrl(integrations.analyticsEndpoint);
  if (!endpoint) return;
  const body = JSON.stringify({ event, linkId, path: window.location.pathname });
  if (navigator.sendBeacon?.(endpoint, body)) return;
  fetch(endpoint, { method: 'POST', body, keepalive: true }).catch(() => {});
}

function element(tag, className, value) {
  const item = document.createElement(tag);
  item.className = className;
  if (value) item.textContent = value;
  return item;
}

const checkoutUrl = httpUrl(integrations.checkoutUrl);
const directory = checkoutUrl ? [...links, {
  id: 'checkout', icon: 'assets/icon-coin.svg',
  title: 'Store', description: 'Browse products and check out.', url: checkoutUrl,
}] : links;

function linkCard(link, url) {
  const card = element('a', link.featured ? 'card featured' : 'card');
  card.href = url;
  card.dataset.link = link.id;
  card.addEventListener('click', () => track('link_click', link.id));
  const icon = element('img', 'icon');
  icon.src = link.icon;
  icon.alt = '';
  icon.width = 32;
  icon.height = 32;
  const label = element('span', 'card-label', link.title);
  const copy = element('span', 'card-copy');
  copy.append(label);
  if (link.detail) copy.append(element('span', 'card-detail', link.detail));
  card.append(icon, copy);
  return card;
}

function render() {
  const now = Date.now();
  const visible = directory.filter(link =>
    (!link.startsAt || Date.parse(link.startsAt) <= now) &&
    (!link.endsAt || Date.parse(link.endsAt) > now)
  );
  const items = visible.flatMap(link => {
    const url = httpUrl(link.url);
    return url ? [linkCard(link, url)] : [];
  });
  cards.replaceChildren(...items);
  if (!items.length) cards.append(element('p', 'empty', 'No links available yet.'));
}

function refreshSchedule() {
  clearTimeout(scheduleTimeout);
  render();
  const now = Date.now();
  const boundaries = directory.flatMap(link => [Date.parse(link.startsAt), Date.parse(link.endsAt)]);
  const next = Math.min(...boundaries.filter(time => time > now));
  if (Number.isFinite(next)) scheduleTimeout = setTimeout(refreshSchedule, Math.min(next - now, 2147483647));
}

const signupAction = httpUrl(integrations.signupAction);
if (signupAction) {
  document.querySelector('#signup').action = signupAction;
  document.querySelector('#newsletter').hidden = false;
}
window.addEventListener('pageshow', refreshSchedule);
document.addEventListener('visibilitychange', () => {
  if (!document.hidden) refreshSchedule();
});
refreshSchedule();
track('page_view');
