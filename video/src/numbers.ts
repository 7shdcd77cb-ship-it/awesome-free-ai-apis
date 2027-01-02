// The counts on the last stations come from the catalogue itself. scripts/banner.py counts the same way.
import catalog from '../../data/catalog.json';

const all = (catalog as {providers: {card_required?: boolean; signup?: string; department?: string}[]}).providers;

export const NUMBERS = [
  all.length,
  all.filter((p) => !p.card_required).length,
  all.filter((p) => p.signup === 'no_account').length,
  all.filter((p) => p.department === '02-parsing-scraping-search').length,
] as const;
