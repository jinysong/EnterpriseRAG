import Gate from "./session";
import "./style.css";
export const metadata = { title: "EnterpriseRAG · Support workspace" };
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <Gate>{children}</Gate>
      </body>
    </html>
  );
}
