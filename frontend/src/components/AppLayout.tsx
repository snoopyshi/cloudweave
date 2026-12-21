import { NavLink, Outlet } from "react-router-dom";

const NAV = [
  { to: "/", label: "生产批次", end: true },
  { to: "/batches/new", label: "新建生产" },
  { to: "/library", label: "素材库" },
  { to: "/history", label: "历史库" },
];

export default function AppLayout() {
  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">
          <p className="brand-cn">织云</p>
          <p className="brand-en">CLOUDWEAVE</p>
        </div>
        <nav>
          {NAV.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) => (isActive ? "nav-link active" : "nav-link")}
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
        <p className="sidebar-foot">单人内容工厂 · 第一版</p>
      </aside>
      <main className="paper">
        <Outlet />
      </main>
    </div>
  );
}
