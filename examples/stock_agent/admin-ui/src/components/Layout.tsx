import { Outlet } from "react-router-dom";
import { CogIcon, BotIcon } from "lucide-react";

export default function Layout() {
  return (
    <div className="flex h-screen bg-gray-50">
      {/* Sidebar */}
      <aside className="w-64 bg-white border-r border-gray-200">
        <div className="p-4 flex items-center gap-2 text-lg font-semibold text-gray-800">
          <BotIcon className="w-6 h-6" />
          Agent Admin
        </div>
        <nav className="px-4 space-y-2">
          <a
            href="/"
            className="flex items-center gap-2 px-3 py-2 rounded hover:bg-gray-100 text-gray-700"
          >
            <CogIcon className="w-5 h-5" />
            Agents
          </a>
        </nav>
      </aside>

      {/* Main */}
      <main className="flex-1 overflow-auto">
        <Outlet />
      </main>
    </div>
  );
}