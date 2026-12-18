import { total, type Item } from "./pricing.js";

export function Cart({ items }: { items: Item[] }) {
  return <div>{total(items)}</div>;
}
