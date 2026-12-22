// The API sends UTC timestamps without a "Z"; without it the browser would read them as local time.
export function parseUtc(timestamp: string): Date {
  return new Date(/[zZ]|[+-]\d\d:\d\d$/.test(timestamp) ? timestamp : `${timestamp}Z`);
}

export const formatLocalDateTime = (timestamp: string) =>
  parseUtc(timestamp).toLocaleString(undefined, { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" });

// Daily buckets are UTC days, so label them in UTC to keep the label matching the bucket.
export const formatBucketDay = (timestamp: string) =>
  parseUtc(timestamp).toLocaleDateString(undefined, { month: "short", day: "numeric", timeZone: "UTC" });
