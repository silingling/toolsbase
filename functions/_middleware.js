const BLOCKED = [
  '/.env', '/wp-admin', '/xmlrpc', '/.git', '/backup', 
  '/sql', '/admin', '/manager', '/cgi-bin', '/vendor'
];

export async function onRequest(context) {
  const url = new URL(context.request.url);
  const path = url.pathname.toLowerCase();
  for (const prefix of BLOCKED) {
    if (path.startsWith(prefix)) {
      return new Response('410 Gone - This path has been blocked permanently.', { 
        status: 410, 
        statusText: 'Gone',
        headers: { 'Cache-Control': 'public, max-age=86400' }
      });
    }
  }
  return context.next();
}