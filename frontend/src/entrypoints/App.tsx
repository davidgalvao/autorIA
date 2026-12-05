// App shell: top navigation and outlet for routes.

import { Outlet, Link, useLocation, useNavigate } from 'react-router-dom';

const NAV_LINKS = [
  { to: '/bibliotecaria', label: 'BibliotecarIA' },
  { to: '/roteiros', label: 'Gestor de Roteiros' },
];

export default function App() {
  const location = useLocation();
  const navigate = useNavigate();

  const ativo = (to: string) => location.pathname === to || location.pathname.startsWith(`${to}/`);

  return (
    <div className="min-h-screen bg-autorIA-neutral-50 text-autorIA-neutral-900">
      <nav className="border-b border-autorIA-neutral-200 bg-white sticky top-0 z-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center gap-2">
              <span className="font-bold text-autorIA-accent-700">autorIA</span>
              <span className="text-xs text-autorIA-neutral-500 uppercase">escritor</span>
            </div>
            <div className="flex items-center gap-1">
              {NAV_LINKS.map((link) => (
                <Link
                  key={link.to}
                  to={link.to}
                  onClick={() => navigate(link.to)}
                  className={[
                    'px-3 py-2 text-sm font-medium rounded-md transition-colors',
                    ativo(link.to)
                      ? 'bg-autorIA-accent-100 text-autorIA-accent-700'
                      : 'text-autorIA-neutral-600 hover:bg-autorIA-neutral-100 hover:text-autorIA-neutral-900',
                  ].join(' ')}
                >
                  {link.label}
                </Link>
              ))}
            </div>
          </div>
        </div>
      </nav>
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        <Outlet />
      </main>
    </div>
  );
}
