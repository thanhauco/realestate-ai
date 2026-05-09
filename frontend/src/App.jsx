import { useState } from 'react';
import Sidebar from './components/Sidebar';
import Dashboard from './components/Dashboard';
import ChatPanel from './components/ChatPanel';
import PropertyList from './components/PropertyList';
import ClientList from './components/ClientList';
import MarketInsights from './components/MarketInsights';

const VIEWS = {
  dashboard: Dashboard,
  chat: ChatPanel,
  properties: PropertyList,
  clients: ClientList,
  insights: MarketInsights,
};

export default function App() {
  const [activeView, setActiveView] = useState('dashboard');
  const [chatContext, setChatContext] = useState(null);

  const navigate = (view, ctx) => {
    setActiveView(view);
    if (ctx) setChatContext(ctx);
  };

  const View = VIEWS[activeView];

  return (
    <div className="app">
      <Sidebar activeView={activeView} onNavigate={navigate} />
      <main className="content">
        <View navigate={navigate} chatContext={chatContext} />
      </main>
    </div>
  );
}
