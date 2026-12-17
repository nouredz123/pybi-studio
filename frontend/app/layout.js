import "./globals.css";

export const metadata = { title: "PyBI Studio", description: "Explore data, build dashboards and train simple models without code." };

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
