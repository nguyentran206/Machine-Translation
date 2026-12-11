import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";
export const metadata: Metadata = { title: "ViTranslate Lab", description: "Vietnamese to English machine translation research and inference playground" };
const links = [["Overview","/"],["Translate","/translate"],["Compare","/compare"],["Benchmarks","/benchmarks"],["Monitoring","/monitoring"],["About","/about"]];
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) { return <html lang="en"><body><div className="shell"><nav className="nav"><Link className="brand" href="/">Vi<span>Translate</span> Lab</Link><div className="navlinks">{links.map(([label,href])=><Link key={href} href={href}>{label}</Link>)}</div></nav>{children}<footer className="footer">Research evidence is traceable to notebooks. Live model inference and deployment status are reported separately.</footer></div></body></html> }
