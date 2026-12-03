export function verificationLink(productId, origin = window.location.origin) {
  const url = `${origin}/marketplace/products/${encodeURIComponent(productId)}`;
  return '/review-check?' + new URLSearchParams({ url, auto:'1' });
}

export function internalProductId(value, origin = window.location.origin) {
  try {
    const url = new URL(value, origin);
    if (url.origin !== origin) return null;
    const match = /^\/marketplace\/products\/([A-Za-z0-9_-]+)\/?$/.exec(url.pathname);
    return match?.[1] ?? null;
  } catch { return null; }
}
