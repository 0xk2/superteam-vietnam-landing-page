// Use ISO 8601 timestamps with a timezone for startsAt and endsAt.
export const links = [
  {
    id: 'learn-solana',
    title: 'Learn about Solana', detail: '2026 Developer Bootcamp',
    url: 'https://solana.com/developers/docs/video-guides/2026-developer-bootcamp', icon: 'assets/icon-lightbulb.svg',
  },
  {
    id: 'register', featured: true,
    title: 'Register for the Winter Challenge',
    url: 'https://forms.gle/uyWChBzPfz81TL1z5', icon: 'assets/icon-hand-metal.svg',
  },
  {
    id: 'winter-challenge',
    title: 'Winter Challenge details',
    url: 'https://vn.superteam.fun/winter-challenge/', icon: 'assets/icon-rocket.svg',
  },
  {
    id: 'earn',
    title: 'Find paid work on Superteam Earn',
    url: 'https://superteam.fun/earn/r/N5ADJJQ', icon: 'assets/icon-coin.svg',
  },
  {
    id: 'telegram',
    title: 'Join our builder group on Telegram',
    url: 'https://t.me/+MW4yPNBWNuU5NjZl', icon: 'assets/icon-telegram.svg',
  },
  {
    id: 'x',
    title: 'Follow us on X',
    url: 'https://x.com/SuperteamVN', icon: 'assets/icon-x-logo.svg',
  },
  {
    id: 'facebook',
    title: 'Follow us on Facebook',
    url: 'https://www.facebook.com/solanasuperteamvietnam', icon: 'assets/icon-facebook.svg',
  },
];

export const integrations = {
  // Public endpoints only. Never include API keys or other secrets here.
  analyticsEndpoint: '', // Receives POST JSON with a page_view or link_click event.
  signupAction: '', // Email provider's public HTML form action that accepts an email field.
  checkoutUrl: '', // Hosted checkout URL. Adds a card when supplied.
};
