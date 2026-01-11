import { Outlet, NavLink, useNavigate } from 'react-router-dom';
import { useDispatch, useSelector } from 'react-redux';
import { RootState } from '../store';
import { logout } from '../store/slices/authSlice';
import { useState } from 'react';

function MainLayout() {
  const dispatch = useDispatch();
  const navigate = useNavigate();
  const { user } = useSelector((state: RootState) => state.auth);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [userMenuOpen, setUserMenuOpen] = useState(false);

  const handleLogout = () => {
    dispatch(logout());
    navigate('/login');
  };

  const navItems = [
    { path: '/dashboard', label: 'Dashboard', icon: 'home' },
    { path: '/diet-plan', label: 'Diet Plan', icon: 'calendar' },
    { path: '/meals', label: 'Meal Tracker', icon: 'utensils' },
    { path: '/health-score', label: 'Health Score', icon: 'chart' },
    { path: '/profile', label: 'Profile', icon: 'user' },
    { path: '/settings', label: 'Settings', icon: 'settings' },
  ];

  const getIcon = (name: string) => {
    const icons: Record<string, JSX.Element> = {
      home: <path d="M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6" />,
      calendar: <path d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />,
      utensils: <><path d="M12 2v7m0 0a4 4 0 01-4 4H7m5-4a4 4 0 004 4h1" /><path d="M7 13v9m10-9v9" /></>,
      chart: <path d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />,
      user: <path d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />,
      settings: <path d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />,
    };
    return (
      <svg className="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
        {icons[name]}
      </svg>
    );
  };

  return (
    <div className="main-layout">
      {/* Sidebar */}
      <aside className={`sidebar ${sidebarOpen ? 'open' : ''}`}>
        <div className="sidebar-header">
          <div className="sidebar-logo">
            <svg width="32" height="32" viewBox="0 0 48 48" fill="none">
              <rect width="48" height="48" rx="10" fill="#0D9488" />
              <path d="M24 12C17.373 12 12 17.373 12 24C12 30.627 17.373 36 24 36C30.627 36 36 30.627 36 24C36 17.373 30.627 12 24 12ZM24 18L26 22H30L27 25L28 29L24 27L20 29L21 25L18 22H22L24 18Z" fill="white" />
            </svg>
            <span>NutriTime</span>
          </div>
          <button className="sidebar-close" onClick={() => setSidebarOpen(false)}>
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <nav className="sidebar-nav">
          {navItems.map((item) => (
            <NavLink
              key={item.path}
              to={item.path}
              className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
              onClick={() => setSidebarOpen(false)}
            >
              {getIcon(item.icon)}
              <span>{item.label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-footer">
          <button className="logout-btn" onClick={handleLogout}>
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
              <path d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
            </svg>
            <span>Sign out</span>
          </button>
        </div>
      </aside>

      {/* Overlay */}
      {sidebarOpen && <div className="sidebar-overlay" onClick={() => setSidebarOpen(false)} />}

      {/* Main Content */}
      <div className="main-content">
        <header className="main-header">
          <button className="menu-btn" onClick={() => setSidebarOpen(true)}>
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M4 6h16M4 12h16M4 18h16" />
            </svg>
          </button>

          <div className="header-spacer" />

          <div className="header-actions">
            <button className="notification-btn">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
                <path d="M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9" />
              </svg>
            </button>

            <div className="user-menu-container">
              <button className="user-menu-btn" onClick={() => setUserMenuOpen(!userMenuOpen)}>
                <div className="user-avatar">
                  {user?.full_name?.charAt(0) || 'U'}
                </div>
                <span className="user-name">{user?.full_name || 'User'}</span>
                <svg className="chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <path d="M19 9l-7 7-7-7" />
                </svg>
              </button>

              {userMenuOpen && (
                <div className="user-dropdown">
                  <NavLink to="/profile" className="dropdown-item" onClick={() => setUserMenuOpen(false)}>
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
                      <path d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
                    </svg>
                    Profile
                  </NavLink>
                  <NavLink to="/settings" className="dropdown-item" onClick={() => setUserMenuOpen(false)}>
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
                      <path d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
                      <circle cx="12" cy="12" r="3" />
                    </svg>
                    Settings
                  </NavLink>
                  <hr className="dropdown-divider" />
                  <button className="dropdown-item" onClick={handleLogout}>
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
                      <path d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
                    </svg>
                    Sign out
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        <main className="page-content">
          <Outlet />
        </main>
      </div>

      <style>{`
                .main-layout {
                    display: flex;
                    min-height: 100vh;
                    background: #F9FAFB;
                }
                
                /* Sidebar */
                .sidebar {
                    display: flex;
                    flex-direction: column;
                    width: 260px;
                    background: white;
                    border-right: 1px solid #E5E7EB;
                    position: fixed;
                    top: 0;
                    left: 0;
                    bottom: 0;
                    transform: translateX(-100%);
                    transition: transform 0.2s ease;
                    z-index: 50;
                }
                
                .sidebar.open {
                    transform: translateX(0);
                }
                
                @media (min-width: 1024px) {
                    .sidebar {
                        position: sticky;
                        top: 0;
                        height: 100vh;
                        transform: translateX(0);
                    }
                }
                
                .sidebar-overlay {
                    position: fixed;
                    inset: 0;
                    background: rgba(0, 0, 0, 0.3);
                    z-index: 40;
                }
                
                @media (min-width: 1024px) {
                    .sidebar-overlay {
                        display: none;
                    }
                }
                
                .sidebar-header {
                    display: flex;
                    align-items: center;
                    justify-content: space-between;
                    padding: 1.25rem 1.25rem 1rem;
                    border-bottom: 1px solid #E5E7EB;
                }
                
                .sidebar-logo {
                    display: flex;
                    align-items: center;
                    gap: 0.625rem;
                }
                
                .sidebar-logo span {
                    font-size: 1.125rem;
                    font-weight: 700;
                    color: #0D9488;
                    letter-spacing: -0.025em;
                }
                
                .sidebar-close {
                    display: flex;
                    padding: 0.375rem;
                    background: none;
                    border: none;
                    cursor: pointer;
                    color: #6B7280;
                }
                
                .sidebar-close svg {
                    width: 20px;
                    height: 20px;
                }
                
                @media (min-width: 1024px) {
                    .sidebar-close {
                        display: none;
                    }
                }
                
                .sidebar-nav {
                    flex: 1;
                    padding: 1rem 0.75rem;
                    overflow-y: auto;
                }
                
                .nav-link {
                    display: flex;
                    align-items: center;
                    gap: 0.75rem;
                    padding: 0.625rem 0.875rem;
                    border-radius: 0.5rem;
                    color: #4B5563;
                    font-size: 0.9375rem;
                    font-weight: 500;
                    text-decoration: none;
                    transition: all 0.15s ease;
                    margin-bottom: 0.25rem;
                }
                
                .nav-link:hover {
                    background: #F3F4F6;
                    color: #111827;
                }
                
                .nav-link.active {
                    background: #F0FDFA;
                    color: #0D9488;
                }
                
                .nav-icon {
                    width: 20px;
                    height: 20px;
                    flex-shrink: 0;
                }
                
                .sidebar-footer {
                    padding: 1rem 0.75rem;
                    border-top: 1px solid #E5E7EB;
                }
                
                .logout-btn {
                    display: flex;
                    align-items: center;
                    gap: 0.75rem;
                    width: 100%;
                    padding: 0.625rem 0.875rem;
                    border-radius: 0.5rem;
                    background: none;
                    border: none;
                    color: #6B7280;
                    font-size: 0.9375rem;
                    font-weight: 500;
                    cursor: pointer;
                    transition: all 0.15s ease;
                }
                
                .logout-btn:hover {
                    background: #FEF2F2;
                    color: #B91C1C;
                }
                
                .logout-btn svg {
                    width: 20px;
                    height: 20px;
                }
                
                /* Main Content */
                .main-content {
                    flex: 1;
                    display: flex;
                    flex-direction: column;
                    min-width: 0;
                }
                
                .main-header {
                    display: flex;
                    align-items: center;
                    gap: 1rem;
                    padding: 0.875rem 1.25rem;
                    background: white;
                    border-bottom: 1px solid #E5E7EB;
                    position: sticky;
                    top: 0;
                    z-index: 30;
                }
                
                .menu-btn {
                    display: flex;
                    padding: 0.5rem;
                    background: none;
                    border: none;
                    cursor: pointer;
                    color: #6B7280;
                    border-radius: 0.375rem;
                }
                
                .menu-btn:hover {
                    background: #F3F4F6;
                }
                
                .menu-btn svg {
                    width: 24px;
                    height: 24px;
                }
                
                @media (min-width: 1024px) {
                    .menu-btn {
                        display: none;
                    }
                }
                
                .header-spacer {
                    flex: 1;
                }
                
                .header-actions {
                    display: flex;
                    align-items: center;
                    gap: 0.5rem;
                }
                
                .notification-btn {
                    display: flex;
                    padding: 0.5rem;
                    background: none;
                    border: none;
                    cursor: pointer;
                    color: #6B7280;
                    border-radius: 0.375rem;
                }
                
                .notification-btn:hover {
                    background: #F3F4F6;
                    color: #111827;
                }
                
                .notification-btn svg {
                    width: 22px;
                    height: 22px;
                }
                
                .user-menu-container {
                    position: relative;
                }
                
                .user-menu-btn {
                    display: flex;
                    align-items: center;
                    gap: 0.5rem;
                    padding: 0.375rem 0.75rem 0.375rem 0.375rem;
                    background: none;
                    border: 1px solid #E5E7EB;
                    border-radius: 9999px;
                    cursor: pointer;
                    transition: all 0.15s ease;
                }
                
                .user-menu-btn:hover {
                    border-color: #D1D5DB;
                    background: #F9FAFB;
                }
                
                .user-avatar {
                    width: 32px;
                    height: 32px;
                    border-radius: 9999px;
                    background: #0D9488;
                    color: white;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    font-size: 0.875rem;
                    font-weight: 600;
                }
                
                .user-name {
                    font-size: 0.875rem;
                    font-weight: 500;
                    color: #374151;
                    max-width: 120px;
                    overflow: hidden;
                    text-overflow: ellipsis;
                    white-space: nowrap;
                }
                
                @media (max-width: 640px) {
                    .user-name {
                        display: none;
                    }
                }
                
                .chevron {
                    width: 16px;
                    height: 16px;
                    color: #9CA3AF;
                }
                
                .user-dropdown {
                    position: absolute;
                    top: calc(100% + 0.5rem);
                    right: 0;
                    min-width: 180px;
                    background: white;
                    border: 1px solid #E5E7EB;
                    border-radius: 0.5rem;
                    box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1);
                    padding: 0.375rem;
                    z-index: 50;
                }
                
                .dropdown-item {
                    display: flex;
                    align-items: center;
                    gap: 0.625rem;
                    width: 100%;
                    padding: 0.5rem 0.75rem;
                    border-radius: 0.375rem;
                    background: none;
                    border: none;
                    color: #4B5563;
                    font-size: 0.875rem;
                    text-decoration: none;
                    cursor: pointer;
                    transition: all 0.1s ease;
                }
                
                .dropdown-item:hover {
                    background: #F3F4F6;
                    color: #111827;
                }
                
                .dropdown-item svg {
                    width: 18px;
                    height: 18px;
                }
                
                .dropdown-divider {
                    margin: 0.375rem 0;
                    border: none;
                    border-top: 1px solid #E5E7EB;
                }
                
                /* Page Content */
                .page-content {
                    flex: 1;
                    padding: 1.5rem;
                }
                
                @media (min-width: 768px) {
                    .page-content {
                        padding: 2rem;
                    }
                }
            `}</style>
    </div>
  );
}

export default MainLayout;
