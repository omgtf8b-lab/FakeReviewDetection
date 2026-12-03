// Labels only: preserve original IDs for analysis, storage and exports.
export function accountLabels(rows = []) {
  const labels = new Map();
  for (const row of rows) {
    const id = row.author_id == null ? '' : String(row.author_id).trim();
    if (!id || id.startsWith('seed-') || /^(unknown|null|none|hidden|undefined|n\/a|0)$/i.test(id)) continue;
    const cluster = /^demo-cluster-(\d+)$/.exec(id);
    const regular = /^demo-(home|fashion|beauty|cooling)-([1-7])-p(\d+)-user-(\d+)$/.exec(id);
    let number = labels.size + 1;
    if (cluster) number = Number(cluster[1]);
    else if (regular) {
      const sector = ['home','fashion','beauty','cooling'].indexOf(regular[1]), shop = Number(regular[2]);
      const slot = (shop <= 5 ? sector * 125 + (shop-1)*25 : 500 + sector*50 + (shop-6)*25) + Number(regular[3])-1;
      number = 1000 + slot * 4000 + Number(regular[4]);
    } else if (/^[1-9]\d*$/.test(id)) number = Number(id);
    if (!labels.has(id)) labels.set(id, `user${String(number).padStart(3, '0')}`);
  }
  return labels;
}
