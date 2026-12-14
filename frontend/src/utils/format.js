const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
  "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

export function formatPlanMinute(minute, planStartIso) {
  const day = Math.floor(minute / 480) + 1;
  const inside = minute % 480;
  const clock = `${String(8 + Math.floor(inside / 60)).padStart(2, "0")}:${String(inside % 60).padStart(2, "0")}`;
  const start = new Date(`${planStartIso}T00:00:00Z`);
  start.setUTCDate(start.getUTCDate() + day - 1);
  const date = `${start.getUTCDate()} ${MONTHS[start.getUTCMonth()]}`;
  return `Day ${day}, ${clock} (${date})`;
}

export function formatMinutes(total) {
  const minutes = Math.round(Number(total) || 0);
  if (minutes < 60) {
    return `${minutes} min`;
  }
  const hours = Math.floor(minutes / 60);
  const rest = minutes % 60;
  return rest ? `${hours} h ${rest} min` : `${hours} h`;
}

export function jobColor(orderId) {
  let hash = 0;
  for (const char of String(orderId)) {
    hash = (hash * 31 + char.charCodeAt(0)) % 360;
  }
  return `hsl(${hash}, 62%, 48%)`;
}
