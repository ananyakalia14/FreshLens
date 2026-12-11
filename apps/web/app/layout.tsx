import type {Metadata} from 'next';
import Script from 'next/script';

export const metadata: Metadata = {
  title: 'FreshLens | Fresh retail intelligence',
  description: 'Batch-level produce monitoring and retail interventions.',
  manifest: '/manifest.webmanifest',
  icons: {icon: '/fresh/icon.png'}
};

export default function Layout({children}: Readonly<{children: React.ReactNode}>) {
  return (
    <html lang="en">
      <head>
        <link rel="stylesheet" href="/fresh/style.css"/>
        <meta name="theme-color" content="#f2ffe8"/>
      </head>
      <body>
        {children}
        <Script src="/fresh/ui.js" type="module" strategy="afterInteractive"/>
      </body>
    </html>
  );
}
