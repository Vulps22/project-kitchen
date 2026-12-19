const yearFormat = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", year: "numeric" });

function parse(iso) {
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(y, m - 1, d);
}

const shortFormat = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short" });

export function printedDate(iso) {
  const date = parse(iso);
  return (date.getFullYear() === new Date().getFullYear() ? shortFormat : yearFormat).format(date);
}

export function relativeDay(daysLeft) {
  if (daysLeft < -1) return `${-daysLeft} days ago`;
  if (daysLeft === -1) return "Yesterday";
  if (daysLeft === 0) return "Today";
  if (daysLeft === 1) return "Tomorrow";
  if (daysLeft < 7) return `In ${daysLeft} days`;
  return null;
}

export function expiryText(daysLeft, expires, status) {
  if (status === "off" && expires == null) return "gone off";
  if (expires == null) return "no date";
  if (daysLeft < -1) return `expired ${-daysLeft} days ago`;
  if (daysLeft === -1) return "expired yesterday";
  if (daysLeft === 0) return "expires today";
  if (daysLeft === 1) return "expires tomorrow";
  if (daysLeft < 14) return `expires in ${daysLeft} days`;
  if (daysLeft < 60) return `expires in ${Math.round(daysLeft / 7)} weeks`;
  return `expires in ${Math.round(daysLeft / 30)} months`;
}

export function expiryTone(daysLeft, expires, status) {
  if (status === "off") return "time-off";
  if (expires == null) return "time-none";
  return daysLeft <= 1 ? "time-soon" : "time-calm";
}
