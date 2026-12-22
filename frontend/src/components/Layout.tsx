import { NavLink, Outlet } from "react-router-dom";
import { useDashboard } from "../api/hooks";

const capitalize = (text: string) => text.charAt(0).toUpperCase() + text.slice(1);

export default function Layout() {
  // Sidebar modules come from the API so new categories show up without a frontend change.
  const { data, isError } = useDashboard();

  return (
    <div className="shell">
      <nav className="sidebar">
        <h1 className="brand">PulseIQ</h1>
        <NavLink to="/" end>Overview</NavLink>
        <p className="nav-heading">Modules</p>
        {data?.categories.map(({ category }) => category).sort().map((category) => (
          <NavLink key={category} to={`/modules/${category}`}>{capitalize(category)}</NavLink>
        ))}
        {isError && <p className="nav-error">Can't reach the API</p>}
      </nav>
      <main className="content"><Outlet /></main>
    </div>
  );
}
