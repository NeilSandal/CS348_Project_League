import { useState, useEffect } from 'react'
import { getPlayers, getChampions, getGameTypes, type Option, type PlayerOption} from './api'
import MatchesPage from './components/MatchesPage'
import ReportPage from './components/ReportPage'

type Screen = 'matches' | 'report'

export default function App() {
  const [screen, setScreen] = useState<Screen>('matches')
  const [players, setPlayers] = useState<PlayerOption[]>([])
  const [champions, setChampions] = useState<Option[]>([])
  const [gameTypes, setGameTypes] = useState<Option[]>([])

  useEffect(() => {
      getPlayers().then(setPlayers)
      getChampions().then(setChampions)
      getGameTypes().then(setGameTypes)
  }, [])

  return (
    <>
      <header className="app-header">
        <div className="app-header-inner">
          <span className="brand">
            <span className="brand-mark" aria-hidden="true"><i /><i /></span>
            Scrim Tracker
          </span>
          <nav className="tabs" aria-label="Screens">
            <button
              type="button"
              className="tab"
              aria-current={screen === 'matches' ? 'page' : undefined}
              onClick={() => setScreen('matches')}
            >
              Matches
            </button>
            <button
              type="button"
              className="tab"
              aria-current={screen === 'report' ? 'page' : undefined}
              onClick={() => setScreen('report')}
            >
              Report
            </button>
          </nav>
        </div>
      </header>

      <main className="page">
        {screen === 'matches' && (
          <MatchesPage
            players={players}
            champions={champions}
            gameTypes={gameTypes}
          />
        )}
        {screen === 'report' && (
          <ReportPage
            players={players}
            champions={champions}
          />
        )}
      </main>
    </>
  )
}
