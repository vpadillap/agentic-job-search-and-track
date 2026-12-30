// The salary the posting itself publishes, shown apart from the agent's suggestion.
import { html } from '../vendor/preact-htm.js';
import { useUi } from './shell.js';

// As a monthly range (hourly, daily, and weekly pay is not converted).
export function offeredMonthly(published) {
  if (!published) return null;
  const divide = { month: 1, year: 12 }[published.period || 'month'];
  if (!divide) return null;
  return { min: Math.round(published.min / divide), max: Math.round(published.max / divide), currency: published.currency };
}

// "$1,200–2,000", or "$25–30 / hour" when the pay cannot be given per month.
export function publishedRange(t, fmt, published) {
  const monthly = offeredMonthly(published);
  const { min, max, currency } = monthly || published;
  const range = min === max ? fmt.money(min, currency) : `${fmt.money(min, currency)}–${fmt.number(max)}`;
  return monthly ? range : `${range} ${t('per.' + published.period)}`;
}

export function PublishedInDetail({ published }) {
  const { t, fmt } = useUi();
  if (!published) return null;
  const suffix = [offeredMonthly(published) && t('per.month'), published.basis && t('basis.' + published.basis)]
    .filter(Boolean).join(' ');
  return html`<p class="published-salary"><strong>${t('detail.publishedSalary')}</strong> ${publishedRange(t, fmt, published)} ${suffix}</p>`;
}
