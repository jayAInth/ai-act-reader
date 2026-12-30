export const longDate = (iso: string, locale = "en-GB") =>
  new Intl.DateTimeFormat(locale, { dateStyle: "long" }).format(new Date(`${iso}T12:00:00`));
