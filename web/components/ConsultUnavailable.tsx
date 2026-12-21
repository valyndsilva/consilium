import Link from "next/link";

export function ConsultUnavailable() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-4 bg-neutral-50 px-8 text-center font-sans dark:bg-neutral-950">
      <p className="text-2xl font-semibold tracking-tight text-neutral-950 dark:text-neutral-50">
        this consultation could not be opened
      </p>
      <p className="max-w-md text-sm text-neutral-500 dark:text-neutral-400">
        a consultation opens only in the browser that started it. if you started this one here,
        check your connection and reload the page.
      </p>
      <Link href="/" className="text-sm text-neutral-700 underline dark:text-neutral-300">
        start a consultation
      </Link>
    </div>
  );
}
