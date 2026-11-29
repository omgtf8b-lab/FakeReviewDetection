export function productBrowserUrl(value) {
  try {
    const url=new URL(value);
    const allowed=['shopee.vn','s.shopee.vn','shope.ee','vn.shp.ee','lazada.vn','tiktok.com','tiktokshop.com'];
    if (!['https:','http:'].includes(url.protocol)||url.username||url.password||url.port||
        !allowed.some(host=>url.hostname===host||url.hostname.endsWith('.'+host))) return null;
    url.protocol='https:';return url.href;
  } catch {return null;}
}
