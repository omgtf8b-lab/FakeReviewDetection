import { writeFileSync } from 'node:fs';
import { createMarketCatalog } from '../frontend-web/src/marketplace/catalogSeed.js';
const output=process.argv[2];
if (!output) throw new Error('Usage: node scripts/export_marketplace_catalog.mjs <output.json>');
writeFileSync(output,JSON.stringify(createMarketCatalog()),'utf8');
console.log('Exported synthetic Marketplace catalog. No production data or credentials included.');
