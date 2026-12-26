import React, { useEffect, useRef, useState } from 'react';
import './style.css';

const API = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const DEFAULT_TEAMS = [
  { name: 'India', category: 'International', flag: '🇮🇳' },
  { name: 'Australia', category: 'International', flag: '🇦🇺' },
  { name: 'England', category: 'International', flag: '🏴' },
  { name: 'Pakistan', category: 'International', flag: '🇵🇰' },
  { name: 'New Zealand', category: 'International', flag: '🇳🇿' },
  { name: 'South Africa', category: 'International', flag: '🇿🇦' },
  { name: 'Sri Lanka', category: 'International', flag: '🇱🇰' },
  { name: 'Bangladesh', category: 'International', flag: '🇧🇩' },
  { name: 'Afghanistan', category: 'International', flag: '🇦🇫' },
  { name: 'West Indies', category: 'International', flag: '🌴' },
  { name: 'Ireland', category: 'International', flag: '🇮🇪' },
  { name: 'Zimbabwe', category: 'International', flag: '🇿🇼' },
  { name: 'Netherlands', category: 'International', flag: '🇳🇱' },
  { name: 'Scotland', category: 'International', flag: '🏴' },
  { name: 'Nepal', category: 'International', flag: '🇳🇵' },
  { name: 'USA', category: 'International', flag: '🇺🇸' },
  { name: 'UAE', category: 'International', flag: '🇦🇪' },
  { name: 'Chennai Super Kings', category: 'IPL', flag: '🦁' },
  { name: 'Mumbai Indians', category: 'IPL', flag: '🔵' },
  { name: 'Royal Challengers Bengaluru', category: 'IPL', flag: '🔴' },
  { name: 'Kolkata Knight Riders', category: 'IPL', flag: '🟣' },
  { name: 'Rajasthan Royals', category: 'IPL', flag: '💗' },
  { name: 'Sunrisers Hyderabad', category: 'IPL', flag: '🟠' },
  { name: 'Delhi Capitals', category: 'IPL', flag: '🔵' },
  { name: 'Punjab Kings', category: 'IPL', flag: '🔴' },
  { name: 'Gujarat Titans', category: 'IPL', flag: '🔷' },
  { name: 'Lucknow Super Giants', category: 'IPL', flag: '🟦' },
  { name: 'Perth Scorchers', category: 'BBL', flag: '🟠' },
  { name: 'Sydney Sixers', category: 'BBL', flag: '💗' },
  { name: 'Melbourne Stars', category: 'BBL', flag: '🟢' },
  { name: 'Brisbane Heat', category: 'BBL', flag: '🔵' },
  { name: 'Hobart Hurricanes', category: 'BBL', flag: '🟣' },
  { name: 'Adelaide Strikers', category: 'BBL', flag: '🔵' },
  { name: 'Sydney Thunder', category: 'BBL', flag: '🟢' },
  { name: 'Melbourne Renegades', category: 'BBL', flag: '🔴' },
  { name: 'Lahore Qalandars', category: 'PSL', flag: '🟢' },
  { name: 'Karachi Kings', category: 'PSL', flag: '🔵' },
  { name: 'Islamabad United', category: 'PSL', flag: '🔴' },
  { name: 'Peshawar Zalmi', category: 'PSL', flag: '🟡' },
  { name: 'Quetta Gladiators', category: 'PSL', flag: '🟣' },
  { name: 'Multan Sultans', category: 'PSL', flag: '🔵' },
];

const SERIES_CATEGORIES = [
  {
    id: 'international',
    icon: '🌍',
    title: 'International Cricket',
    description: 'International match centre',
    tournaments: [
      'ICC Cricket World Cup',
      'ICC T20 World Cup',
      'World Test Championship',
      'International Bilateral Series',
    ],
  },
  {
    id: 't20',
    icon: '🏆',
    title: 'T20 Leagues',
    description: 'Short-format tournaments',
    tournaments: [
      'Indian Premier League (IPL)',
      'Big Bash League (BBL)',
      'Pakistan Super League (PSL)',
    ],
  },
  {
    id: 'domestic',
    icon: '🏏',
    title: 'Domestic Cricket',
    description: 'Domestic match formats',
    tournaments: [
      'Ranji Trophy',
      'Vijay Hazare Trophy',
      'Duleep Trophy',
      'Sheffield Shield',
    ],
  },
  {
    id: 'oneday',
    icon: '⭐',
    title: 'One Day Cricket',
    description: 'ODI and List A matches',
    tournaments: [
      'ICC Cricket World Cup',
      'ICC Champions Trophy',
      'International ODI Series',
      'Domestic List A Cricket',
    ],
  },
];

const INTERNATIONAL_TEAM_NAMES = new Set(
  DEFAULT_TEAMS
    .filter(team => team.category === 'International')
    .map(team => team.name)
);

const FRANCHISE_TEAM_NAMES = new Set(
  DEFAULT_TEAMS
    .filter(team => ['IPL', 'BBL', 'PSL'].includes(team.category))
    .map(team => team.name)
);

async function apiRequest(path, options = {}, token = null) {
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  };
  if (token) headers.Authorization = `Bearer ${token}`;

  const response = await fetch(`${API}${path}`, { ...options, headers });
  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    throw new Error(
      data.detail || data.message || `Request failed: ${response.status}`
    );
  }
  return data;
}

function getOvers(legalBalls) {
  return `${Math.floor(legalBalls / 6)}.${legalBalls % 6}`;
}

function getBattingStatus(player) {
  const runs = Number(player.runs || 0);
  const balls = Number(player.balls || 0);
  const dismissal = String(player.dismissal || '').trim();

  if (player.out === true) {
    return dismissal && dismissal.toLowerCase() !== 'did not bat'
      ? dismissal
      : 'Out';
  }

  if (runs > 0 || balls > 0) {
    return 'Not out';
  }

  if (dismissal.toLowerCase() === 'did not bat') {
    return 'Did not bat';
  }

  return dismissal || 'Not out';
}

function getMatchFormat(item) {
  return String(item?.format || item?.match_format || 'T20').toUpperCase();
}

function getMatchStatus(item) {
  return String(item?.status || 'LIVE').toUpperCase();
}

function getFirstBattingTeam(item) {
  const first = item?.batting_first;
  if (first === 'team1') return item?.team1;
  if (first === 'team2') return item?.team2;
  if (first && [item?.team1, item?.team2].includes(first)) return first;
  return item?.team1 || 'India';
}

function getTeamInningsNumbers(item, teamName) {
  const first = getFirstBattingTeam(item);
  const isFirst = teamName === first;
  if (getMatchFormat(item) === 'TEST') return isFirst ? [1, 4] : [2, 3];
  return isFirst ? [1] : [2];
}

function getTeamInnings(item, teamName) {
  const innings = Array.isArray(item?.innings_scores) ? item.innings_scores : [];
  const expected = getTeamInningsNumbers(item, teamName);

  return innings
    .filter(row => row.batting_team
      ? row.batting_team === teamName
      : expected.includes(Number(row.innings)))
    .sort((a, b) => Number(a.innings) - Number(b.innings));
}

function getTeamScore(item, teamNumber) {
  const team = teamNumber === 1 ? item?.team1 || 'India' : item?.team2 || 'Australia';
  const innings = getTeamInnings(item, team);

  if (innings.length) {
    const latest = innings[innings.length - 1];
    return `${latest.runs ?? latest.score ?? 0}/${latest.wickets ?? 0}`;
  }
  if (item?.batting_team === team) {
    return `${item?.runs ?? 0}/${item?.wickets ?? 0}`;
  }
  return '0/0';
}

function getTeamOvers(item, teamName) {
  const innings = getTeamInnings(item, teamName);
  if (innings.length) return innings[innings.length - 1].overs ?? '0.0';
  return item?.batting_team === teamName ? item?.overs ?? '0.0' : '0.0';
}

function getTeamStatus(item, teamName) {
  if (getTeamInnings(item, teamName).length) return 'Previous innings';
  return item?.batting_team === teamName ? 'Currently batting' : 'Yet to bat';
}

function normalizeTeams(data) {
  let list = [];
  if (Array.isArray(data)) list = data;
  else if (Array.isArray(data?.teams)) list = data.teams;
  else if (data && typeof data === 'object') {
    list = Object.entries(data).flatMap(([category, values]) =>
      Array.isArray(values)
        ? values.map(team => typeof team === 'string'
          ? { name: team, category, flag: '🏏' }
          : { ...team, category: team.category || category })
        : []
    );
  }

  return list.map(team => typeof team === 'string'
    ? { name: team, category: 'Other', flag: '🏏' }
    : {
        name: team.name || team.team_name || team.short_name,
        category: team.category || team.type || 'Other',
        flag: team.flag || '🏏',
      }
  ).filter(team => team.name);
}

function calculateAwards(scorecards) {
  const batters = {};
  const bowlers = {};

  scorecards.forEach(card => {
    (card.batting || []).forEach(player => {
      if (!player.name) return;
      const item = batters[player.name] ||= {
        name: player.name, runs: 0, balls: 0, fours: 0, sixes: 0,
      };
      item.runs += Number(player.runs || 0);
      item.balls += Number(player.balls || 0);
      item.fours += Number(player.fours || 0);
      item.sixes += Number(player.sixes || 0);
    });

    (card.bowling || []).forEach(player => {
      if (!player.name) return;
      const item = bowlers[player.name] ||= {
        name: player.name, wickets: 0, runs: 0, balls: 0,
      };
      item.wickets += Number(player.wickets || 0);
      item.runs += Number(player.runs || 0);
      const parts = String(player.overs || '0.0').split('.');
      item.balls += Number(parts[0] || 0) * 6 + Number(parts[1] || 0);
    });
  });

  const batting = Object.values(batters).sort((a, b) => b.runs - a.runs);
  const bowling = Object.values(bowlers).map(player => ({
    ...player,
    overs: getOvers(player.balls),
    economy: player.balls
      ? Number((player.runs / (player.balls / 6)).toFixed(2))
      : 0,
  })).sort((a, b) => b.wickets - a.wickets || a.economy - b.economy);

  const candidates = {};
  batting.forEach(player => {
    candidates[player.name] = {
      name: player.name, runs: player.runs, wickets: 0, points: player.runs,
    };
  });
  bowling.forEach(player => {
    candidates[player.name] ||= {
      name: player.name, runs: 0, wickets: 0, points: 0,
    };
    candidates[player.name].wickets += player.wickets;
    candidates[player.name].points += player.wickets * 20;
  });

  const playerOfMatch = Object.values(candidates).sort((a, b) =>
    b.points - a.points || b.runs - a.runs || b.wickets - a.wickets
  )[0] || null;

  return {
    topScorer: batting[0] || null,
    bestBowler: bowling[0] || null,
    playerOfMatch,
  };
}

export default function App() {
  const [matches, setMatches] = useState([]);
  const [match, setMatch] = useState(null);
  const [balls, setBalls] = useState([]);
  const [scorecard, setScorecard] = useState(null);
  const [allScorecards, setAllScorecards] = useState([]);
  const [awards, setAwards] = useState(null);
  const [awardsLoading, setAwardsLoading] = useState(false);
  const [teams, setTeams] = useState(DEFAULT_TEAMS);

  const [selectedTeam1, setSelectedTeam1] = useState('India');
  const [selectedTeam2, setSelectedTeam2] = useState('Australia');
  const [battingFirst, setBattingFirst] = useState('team1');
  const [matchFormat, setMatchFormat] = useState('T20');
  const [startingMatch, setStartingMatch] = useState(false);

  const [token, setToken] = useState(() => localStorage.getItem('token') || '');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [name, setName] = useState('');
  const [mode, setMode] = useState('login');
  const [loading, setLoading] = useState(false);

  const [bucket, setBucket] = useState('0-5');
  const [predictionLoading, setPredictionLoading] = useState(false);
  const [question, setQuestion] = useState('');
  const [answer, setAnswer] = useState('');
  const [message, setMessage] = useState('');
  const [chat, setChat] = useState([]);
  const [leaderboard, setLeaderboard] = useState([]);

  const [activeTab, setActiveTab] = useState('home');
  const [seriesCategory, setSeriesCategory] = useState(null);
  const [matchDetailsTab, setMatchDetailsTab] = useState('summary');
  const [selectedInnings, setSelectedInnings] = useState(1);
  const [searchText, setSearchText] = useState('');
  const [lightTheme, setLightTheme] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [error, setError] = useState('');

  const socketRef = useRef(null);
  const scorecardRequestRef = useRef(0);
  const awardsRequestRef = useRef(0);

  const matchId = match?.id || match?.match_id;
  const safeBalls = Array.isArray(balls) ? balls : [];
  const request = (path, options = {}) => apiRequest(path, options, token);

  async function loadTeams() {
    try {
      const data = await apiRequest('/api/teams');
      const apiTeams = normalizeTeams(data);
      if (apiTeams.length) {
        const merged = [...apiTeams];
        DEFAULT_TEAMS.forEach(team => {
          if (!merged.some(item => item.name === team.name)) merged.push(team);
        });
        setTeams(merged);
      }
    } catch (err) {
      console.warn('Using built-in team directory:', err.message);
      setTeams(DEFAULT_TEAMS);
    }
  }

  async function authenticate(event) {
    event.preventDefault();
    setError('');
    setLoading(true);
    try {
      const endpoint = mode === 'login' ? '/api/auth/login' : '/api/auth/signup';
      const body = mode === 'login'
        ? { email, password }
        : { email, password, name };
      const data = await apiRequest(endpoint, {
        method: 'POST',
        body: JSON.stringify(body),
      });
      const newToken = data.access_token || data.token;
      if (!newToken) throw new Error('No login token was returned.');
      localStorage.setItem('token', newToken);
      setToken(newToken);
      setPassword('');
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  function logout() {
    localStorage.removeItem('token');
    setToken('');
    setChat([]);
    setLeaderboard([]);
    setAnswer('');
    setQuestion('');
    setMessage('');
    setError('');
  }

  async function loadMatches() {
    try {
      const data = await apiRequest('/api/matches');
      const list = Array.isArray(data) ? data : data.matches || [];
      setMatches(list);
      if (list.length) {
        setMatch(previous => {
          const previousId = previous?.id || previous?.match_id;
          return list.find(item =>
            (item.id || item.match_id) === previousId
          ) || list[0];
        });
      }
      return list;
    } catch (err) {
      setError(err.message);
      return [];
    }
  }

  function selectMatch(item) {
    setMatch(item);
    setSelectedInnings(Number(item?.innings || 1));
    setMatchDetailsTab('summary');
    setActiveTab('match-details');
    setMobileMenuOpen(false);
    setError('');
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  function openSeriesCategory(category) {
  setSeriesCategory(category);
  setActiveTab('series');
  setMobileMenuOpen(false);
  setError('');
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

function getSeriesMatches(category) {
  if (!category) return [];

  return matches.filter(item => {
    const team1 = item.team1 || '';
    const team2 = item.team2 || '';
    const format = getMatchFormat(item);

    switch (category.id) {
      case 'international':
        return (
          INTERNATIONAL_TEAM_NAMES.has(team1) &&
          INTERNATIONAL_TEAM_NAMES.has(team2)
        );

      case 't20':
        return (
          format === 'T20' &&
          FRANCHISE_TEAM_NAMES.has(team1) &&
          FRANCHISE_TEAM_NAMES.has(team2)
        );

      case 'domestic':
        return (
          FRANCHISE_TEAM_NAMES.has(team1) &&
          FRANCHISE_TEAM_NAMES.has(team2)
        );

      case 'oneday':
        return format === 'ODI' || format === 'LIST A';

      default:
        return false;
    }
  });
}

  function goToSection(sectionId) {
    setActiveTab('home');
    setMobileMenuOpen(false);
    if (sectionId === 'home-top') {
      window.scrollTo({ top: 0, behavior: 'smooth' });
      return;
    }
    setTimeout(() => {
      document.getElementById(sectionId)?.scrollIntoView({
        behavior: 'smooth', block: 'start',
      });
    }, 50);
  }

  function changeTeam1(value) {
    setSelectedTeam1(value);
    if (value === selectedTeam2) {
      const replacement = teams.find(team => team.name !== value);
      if (replacement) setSelectedTeam2(replacement.name);
    }
  }

  function changeTeam2(value) {
    setSelectedTeam2(value);
    if (value === selectedTeam1) {
      const replacement = teams.find(team => team.name !== value);
      if (replacement) setSelectedTeam1(replacement.name);
    }
  }

  async function loadBalls(id) {
    if (!id) return;
    try {
      const data = await apiRequest(`/api/matches/${id}/balls?since=0`, {}, token);
      setBalls(Array.isArray(data) ? data : data.balls || []);
    } catch (err) {
      console.error('Could not load balls:', err);
    }
  }

  async function loadScorecard(id, innings) {
    if (!id) return;
    const requestNumber = ++scorecardRequestRef.current;
    try {
      const data = await apiRequest(
        `/api/matches/${id}/scorecard?innings=${innings || 1}`, {}, token
      );
      if (requestNumber === scorecardRequestRef.current) setScorecard(data);
    } catch (err) {
      console.error('Scorecard error:', err);
      if (requestNumber === scorecardRequestRef.current) setScorecard(null);
    }
  }

  async function loadMatchAwards(id, format) {
    if (!id) return;
    const requestNumber = ++awardsRequestRef.current;
    setAwardsLoading(true);
    try {
      const count = format === 'TEST' ? 4 : 2;
      const cards = await Promise.all(
        Array.from({ length: count }, (_, index) =>
          apiRequest(`/api/matches/${id}/scorecard?innings=${index + 1}`, {}, token)
        )
      );
      if (requestNumber !== awardsRequestRef.current) return;
      setAllScorecards(cards);
      setAwards(calculateAwards(cards));
    } catch (err) {
      console.error('Could not calculate match awards:', err);
    } finally {
      if (requestNumber === awardsRequestRef.current) setAwardsLoading(false);
    }
  }

  async function loadLeaderboard(id) {
    if (!id) return;
    try {
      const data = await apiRequest(`/api/matches/${id}/leaderboard`, {}, token);
      setLeaderboard(Array.isArray(data) ? data : data.leaderboard || []);
    } catch (err) {
      console.error('Leaderboard error:', err);
    }
  }

  async function startMatch() {
    if (startingMatch) return;
    if (!selectedTeam1 || !selectedTeam2 || selectedTeam1 === selectedTeam2) {
      setError('Please select two different teams.');
      return;
    }

    if (!window.confirm(
      `Start a new ${matchFormat} match?\n\n${selectedTeam1} vs ${selectedTeam2}\n\n${battingFirst === 'team1' ? selectedTeam1 : selectedTeam2} will bat first.`
    )) return;

    setStartingMatch(true);
    setError('');
    try {
      const result = await apiRequest('/api/matches/start', {
        method: 'POST',
        body: JSON.stringify({
          match_format: matchFormat,
          team1: selectedTeam1,
          team2: selectedTeam2,
          batting_first: battingFirst,
        }),
      });

      setBalls([]);
      setScorecard(null);
      setAllScorecards([]);
      setAwards(null);
      setLeaderboard([]);
      setChat([]);
      setSelectedInnings(1);

      const list = await loadMatches();
      const returned = result?.match || result?.data?.match || result?.data || result;
      const returnedId = returned?.id || returned?.match_id || result?.match_id;
      const created = list.find(item =>
        (item.id || item.match_id) === returnedId
      ) || list.find(item =>
        item.team1 === selectedTeam1 &&
        item.team2 === selectedTeam2 &&
        getMatchFormat(item) === matchFormat
      ) || list[0];

      if (!created) throw new Error('New match was not found in /api/matches.');
      setMatch(created);
      setActiveTab('match-details');
      setMatchDetailsTab('summary');
      await Promise.all([
        loadBalls(created.id || created.match_id),
        loadScorecard(created.id || created.match_id, 1),
        loadLeaderboard(created.id || created.match_id),
      ]);
    } catch (err) {
      setError(err.message);
    } finally {
      setStartingMatch(false);
    }
  }

  useEffect(() => {
    loadTeams();
    loadMatches();
    const timer = setInterval(loadMatches, 3000);
    return () => clearInterval(timer);
  }, []);

  useEffect(() => {
    if (!matchId) return;
    loadBalls(matchId);
    loadLeaderboard(matchId);
    loadScorecard(matchId, selectedInnings);
    const timer = setInterval(() => {
      loadLeaderboard(matchId);
      loadScorecard(matchId, selectedInnings);
    }, 3000);
    return () => clearInterval(timer);
  }, [matchId, token, selectedInnings]);

  useEffect(() => {
    if (match?.innings) setSelectedInnings(Number(match.innings));
  }, [match?.innings]);

  useEffect(() => {
    if (getMatchStatus(match) === 'COMPLETED' && matchId) {
      loadMatchAwards(matchId, getMatchFormat(match));
    } else {
      setAwards(null);
      setAllScorecards([]);
    }
  }, [match?.status, matchId, match?.format, token]);

  useEffect(() => {
    if (!matchId) return;
    const wsURL = API.replace(/^http/, 'ws') + `/ws?matchId=${matchId}&since=0`;
    const ws = new WebSocket(wsURL);
    socketRef.current = ws;

    ws.onmessage = event => {
      try {
        const data = JSON.parse(event.data);
        if (data.type === 'ball') {
          setBalls(previous => previous.some(ball => ball.seq === data.seq)
            ? previous : [...previous, data]);
          loadLeaderboard(matchId);
          loadScorecard(matchId, data.innings || selectedInnings);
          loadMatches();
        }
      } catch (err) {
        console.error('WebSocket message error:', err);
      }
    };
    ws.onerror = err => console.error('WebSocket error:', err);
    return () => {
      ws.close();
      socketRef.current = null;
    };
  }, [matchId, token]);

  async function submitPrediction(event) {
    event.preventDefault();
    if (!token || !matchId) {
      setError('Please login first.');
      return;
    }
    setPredictionLoading(true);
    setError('');
    try {
      const innings = match?.innings || 1;
      const legalBalls = safeBalls.filter(ball =>
        Number(ball.innings) === Number(innings) && ball.legal !== false
      ).length;
      const over = Math.floor(legalBalls / 6) + 1;
      await request(`/api/matches/${matchId}/predictions`, {
        method: 'POST',
        body: JSON.stringify({ innings, over, bucket }),
      });
      await loadLeaderboard(matchId);
      alert('Prediction submitted successfully!');
    } catch (err) {
      setError(err.message);
    } finally {
      setPredictionLoading(false);
    }
  }

  async function sendChat(event) {
    event.preventDefault();
    if (!token || !matchId || !message.trim()) return;
    try {
      const data = await request(`/api/matches/${matchId}/chat`, {
        method: 'POST',
        body: JSON.stringify({ text: message.trim() }),
      });
      setChat(previous => [...previous, data.message || data]);
      setMessage('');
    } catch (err) {
      setError(err.message);
    }
  }

  async function askMatch(event) {
    event.preventDefault();
    if (!token || !matchId || !question.trim()) {
      setError('Login and select a match before asking.');
      return;
    }
    setError('');
    setAnswer('Thinking...');
    try {
      const data = await request(`/api/matches/${matchId}/ask`, {
        method: 'POST',
        body: JSON.stringify({ question: question.trim() }),
      });
      setAnswer(data.answer || 'No answer available.');
      setQuestion('');
    } catch (err) {
      setAnswer('');
      setError(err.message);
    }
  }

  const latestBall = safeBalls[safeBalls.length - 1] || null;
  const recentBalls = safeBalls.slice(-8);
  const batting = scorecard?.batting || [];
  const bowling = scorecard?.bowling || [];
  const fallOfWickets = scorecard?.fall_of_wickets || [];
  const partnerships = scorecard?.partnerships || [];
  const currentPartnership = scorecard?.current_partnership || null;
  const currentInnings = match?.innings || 1;
  const currentBattingTeam = match?.batting_team || '—';
  const matchResult = match?.result || null;
  const firstBattingTeam = getFirstBattingTeam(match);

  function inningsTeam(number) {
    const second = firstBattingTeam === match?.team1 ? match?.team2 : match?.team1;
    if (getMatchFormat(match) === 'TEST') {
      return number === 1 || number === 4 ? firstBattingTeam : second;
    }
    return number === 1 ? firstBattingTeam : second;
  }

  const inningsCount = getMatchFormat(match) === 'TEST' ? 4 : 2;
  const filteredMatches = matches.filter(item => {
    const search = searchText.trim().toLowerCase();
    if (!search) return true;
    return [
      item.team1, item.team2, item.format, item.match_format,
      item.status, item.result_summary,
    ].some(value => String(value || '').toLowerCase().includes(search));
  });
  const liveMatches = filteredMatches.filter(item => getMatchStatus(item) !== 'COMPLETED');
  const teamNames = [...new Set([
    ...teams.map(team => team.name),
    ...matches.flatMap(item => [item.team1, item.team2]).filter(Boolean),
  ])];

  const navItems = [
    ['Home', 'home-top'],
    ['Series', 'series-section'],
    ['Teams', 'teams-section'],
    ['Fixtures', 'fixtures-section'],
    ['Stats Corner', 'stats-section'],
    ['Rankings', 'rankings-section'],
    ['News', 'news-section'],
  ];

  function renderBattingTable() {
    return batting.length ? (
      <div className="scorecard-table-wrap">
        <table className="scorecard-table">
          <thead>
            <tr>
              <th>Batter</th>
              <th>Dismissal</th>
              <th>R</th>
              <th>B</th>
              <th>4s</th>
              <th>6s</th>
              <th>SR</th>
            </tr>
          </thead>
          <tbody>
            {batting.map((player, index) => (
              <tr key={`${player.name}-${index}`}>
                <td><strong>{player.name}</strong></td>
                <td className="dismissal-cell">{getBattingStatus(player)}</td>
                <td>{player.runs ?? 0}</td>
                <td>{player.balls ?? 0}</td>
                <td>{player.fours ?? 0}</td>
                <td>{player.sixes ?? 0}</td>
                <td>{player.strike_rate ?? '0.00'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    ) : <p className="muted">Batting data is not available for this innings yet.</p>;
  }

  function renderBowlingTable() {
    return bowling.length ? (
      <div className="scorecard-table-wrap">
        <table className="scorecard-table">
          <thead>
            <tr>
              <th>Bowler</th><th>O</th><th>M</th><th>R</th><th>W</th><th>Econ</th>
            </tr>
          </thead>
          <tbody>
            {bowling.map((player, index) => (
              <tr key={`${player.name}-${index}`}>
                <td><strong>{player.name}</strong></td>
                <td>{player.overs}</td>
                <td>{player.maidens ?? 0}</td>
                <td>{player.runs}</td>
                <td>{player.wickets}</td>
                <td>{player.economy}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    ) : <p className="muted">Bowling data is not available for this innings yet.</p>;
  }

  function renderPartnerships() {
    const previousPartnerships = partnerships.filter(item => !item.is_current);

    return (
      <section className="panel partnership-panel">
        <div className="section-heading">
          <div>
            <span className="eyebrow">BATTING STAND</span>
            <h2>🤝 Partnerships</h2>
          </div>
          <span className="muted">
            {previousPartnerships.length} completed
          </span>
        </div>

        {currentPartnership ? (
          <div className="current-partnership">
            <div className="partnership-current-heading">
              <span className="live-dot">● LIVE PARTNERSHIP</span>
              <strong>{currentPartnership.runs} runs</strong>
            </div>

            <div className="partnership-batters">
              <div className="partnership-batter">
                <strong>{currentPartnership.batter1}</strong>
                <span>{currentPartnership.batter1_runs} runs</span>
              </div>
              <span className="partnership-plus">+</span>
              <div className="partnership-batter">
                <strong>{currentPartnership.batter2}</strong>
                <span>{currentPartnership.batter2_runs} runs</span>
              </div>
            </div>

            <div className="partnership-footer">
              <span>{currentPartnership.balls} balls</span>
              <span>
                {currentPartnership.balls
                  ? (currentPartnership.runs / currentPartnership.balls * 6).toFixed(2)
                  : '0.00'} run rate
              </span>
            </div>
          </div>
        ) : (
          <p className="muted">
            No active partnership. The next partnership will appear when the
            new batters face a delivery.
          </p>
        )}

        <div className="previous-partnerships">
          <h3>Previous Partnerships</h3>
          {previousPartnerships.length ? (
            <div className="partnership-list">
              {[...previousPartnerships].reverse().map((item, index) => (
                <div className="partnership-row" key={`${item.batter1}-${item.batter2}-${index}`}>
                  <div className="partnership-row-main">
                    <div>
                      <strong>{item.batter1}</strong>
                      <span>{item.batter1_runs} runs</span>
                    </div>
                    <span className="partnership-separator">+</span>
                    <div>
                      <strong>{item.batter2}</strong>
                      <span>{item.batter2_runs} runs</span>
                    </div>
                  </div>

                  <div className="partnership-row-score">
                    <strong>{item.runs}</strong>
                    <span>{item.balls} balls</span>
                  </div>

                  {item.wicket && (
                    <p className="partnership-wicket">
                      Wicket: {item.wicket.batter} · {item.wicket.dismissal}
                      {item.wicket.over ? ` · ${item.wicket.over} overs` : ''}
                    </p>
                  )}
                </div>
              ))}
            </div>
          ) : (
            <p className="muted">No completed partnerships yet.</p>
          )}
        </div>
      </section>
    );
  }

  function renderScorecardPanels() {
    return (
      <>
        <section className="panel">
          <div className="section-heading">
            <h2>🏏 {scorecard?.batting_team || inningsTeam(selectedInnings)} Batting</h2>
            <span className="muted">Innings {selectedInnings}</span>
          </div>
          {renderBattingTable()}
          <div className="scorecard-extras">
            <strong>Extras</strong>
            <span>{scorecard?.extras ?? 0}</span>
          </div>
          <p className="muted scorecard-note">
            Extras are shown as the total supplied by the simulator. Individual
            wide, no-ball, bye and leg-bye breakdowns are not currently stored.
          </p>
        </section>

        {renderPartnerships()}

        <section className="panel">
          <h2>🎯 Bowling</h2>
          {renderBowlingTable()}
        </section>

        <section className="panel">
          <h2>📉 Fall of Wickets</h2>
          {fallOfWickets.length ? (
            <div className="scorecard-table-wrap">
              <table className="scorecard-table">
                <thead>
                  <tr><th>Wicket</th><th>Score</th><th>Batter</th><th>Dismissal</th><th>Over</th></tr>
                </thead>
                <tbody>
                  {fallOfWickets.map((item, index) => (
                    <tr key={`${item.wicket}-${index}`}>
                      <td>{item.wicket}</td>
                      <td>{item.score}</td>
                      <td>{item.batter}</td>
                      <td>{item.dismissal || 'Out'}</td>
                      <td>{item.over}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : <p className="muted">No wickets have fallen in this innings yet.</p>}
        </section>
      </>
    );
  }

  return (
    <div className={`app ${lightTheme ? 'light-theme' : ''}`}>
      <header className="topbar" id="home-top">
        <div className="brand">
          <span className="brand-icon">🏏</span>
          <div><h1>Krikbuzz</h1><small>CRICKET LIVE</small></div>
        </div>
        <div className="header-right">
          <span className={
            getMatchStatus(match) === 'COMPLETED'
              ? 'status-pill completed' : 'status-pill live'
          }>
            {getMatchStatus(match) === 'COMPLETED' ? 'COMPLETED' : '● LIVE'}
          </span>
          <button className="theme-toggle" onClick={() => setLightTheme(value => !value)}>
            {lightTheme ? '☾' : '☀'}
          </button>
          {token && <button className="logout-btn" onClick={logout}>Logout</button>}
          <button className="mobile-menu-button"
            onClick={() => setMobileMenuOpen(value => !value)}>
            {mobileMenuOpen ? '✕' : '☰'}
          </button>
        </div>
      </header>

      <nav className={`main-nav ${mobileMenuOpen ? 'nav-open' : ''}`}>
        <div className="main-nav-inner">
          {navItems.map(([label, section]) => (
            <button key={section} className="main-nav-link"
              onClick={() => goToSection(section)}>{label}</button>
          ))}
          <button className="main-nav-link" onClick={() => {
            setActiveTab('chat');
            setMobileMenuOpen(false);
            window.scrollTo({ top: 0, behavior: 'smooth' });
          }}>More</button>
        </div>
      </nav>

      {error && <div className="error">{error}
        <button onClick={() => setError('')}>×</button>
      </div>}

      {!token && (
        <section className="panel auth-card">
          <div className="auth-logo">🏏</div>
          <h2>{mode === 'login' ? 'Welcome Back' : 'Create Account'}</h2>
          <p className="muted">Sign in to enjoy the Krikbuzz experience.</p>
          <form onSubmit={authenticate}>
            {mode === 'signup' && <input placeholder="Your Name" value={name}
              onChange={e => setName(e.target.value)} required />}
            <input type="email" placeholder="Email Address" value={email}
              onChange={e => setEmail(e.target.value)} required />
            <input type="password" placeholder="Password" value={password}
              onChange={e => setPassword(e.target.value)} required />
            <button type="submit" disabled={loading}>
              {loading ? 'Please wait...' : mode === 'login' ? 'Login' : 'Sign Up'}
            </button>
          </form>
          <button className="secondary-btn"
            onClick={() => setMode(mode === 'login' ? 'signup' : 'login')}>
            {mode === 'login' ? 'Create account' : 'Back to login'}
          </button>
        </section>
      )}

      <main className="dashboard">
        {activeTab === 'home' && (
          <>
            <section className="home-welcome">
              <div>
                <span className="eyebrow">YOUR CRICKET DESTINATION</span>
                <h2>Cricket, <span>Beyond Boundaries.</span></h2>
                <p>Follow match action, explore scorecards and enjoy every moment.</p>
              </div>
              <div className="welcome-ball">🏏</div>
            </section>

            <section className="panel top-matches-panel">
              <div className="section-heading">
                <div><span className="eyebrow">CREX-INSPIRED MATCH CENTRE</span>
                  <h2>Top Matches</h2></div>
                <span className="section-live-count">{liveMatches.length} LIVE</span>
              </div>
              <div className="match-search">
                <span>⌕</span>
                <input type="search" placeholder="Search teams or match format..."
                  value={searchText} onChange={e => setSearchText(e.target.value)} />
                {searchText && <button onClick={() => setSearchText('')}>Clear</button>}
              </div>
              <div className="match-filter-heading">
                <strong>Live & Recent Matches</strong>
                <span>{filteredMatches.length} found</span>
              </div>
              {filteredMatches.length ? (
                <div className="top-match-grid">
                  {filteredMatches.map((item, index) => {
                    const completed = getMatchStatus(item) === 'COMPLETED';
                    return (
                      <button className={`top-match-card ${
                        (item.id || item.match_id) === matchId ? 'selected-match' : ''
                      }`} key={item.id || item.match_id || index}
                        onClick={() => selectMatch(item)}>
                        <div className="top-match-card-heading">
                          <span>{getMatchFormat(item)} MATCH</span>
                          <span className={`mini-status ${completed ? 'completed' : 'live'}`}>
                            {completed ? 'COMPLETED' : '● LIVE'}
                          </span>
                        </div>
                        <div className="mini-team-row">
                          <span className="mini-team-name">🏏 {item.team1 || 'India'}</span>
                          <strong>{getTeamScore(item, 1)}</strong>
                        </div>
                        <div className="mini-team-row">
                          <span className="mini-team-name">🏏 {item.team2 || 'Australia'}</span>
                          <strong>{getTeamScore(item, 2)}</strong>
                        </div>
                        <div className="top-match-card-footer">
                          <span>{completed ? item.result_summary || 'Match completed' : `${item.overs ?? '0.0'} overs`}</span>
                          <span>View match →</span>
                        </div>
                      </button>
                    );
                  })}
                </div>
              ) : <div className="empty-state"><span>🏏</span>
                <strong>No matching matches</strong><p>Try another team name or format.</p>
              </div>}
            </section>

            <section className="panel" id="series-section">
  <div className="section-heading">
    <h2>Popular Series</h2>
  </div>

  <div className="series-grid">
    {SERIES_CATEGORIES.map(category => (
      <button
        type="button"
        className="series-card"
        key={category.id}
        onClick={() => openSeriesCategory(category)}
        aria-label={`Open ${category.title}`}
        style={{
          width: '100%',
          border: 'none',
          textAlign: 'left',
          cursor: 'pointer',
          color: 'inherit',
          font: 'inherit',
        }}
      >
        <span>{category.icon}</span>

        <div>
          <strong>{category.title}</strong>
          <small>{category.description}</small>
        </div>

        <span className="series-arrow">›</span>
      </button>
    ))}
  </div>

  <p className="muted series-note">
    Explore cricket categories and available matches.
    Official tournament schedules require a cricket data provider.
  </p>
</section>

            <section className="panel" id="teams-section">
              <div className="section-heading"><h2>Teams</h2>
                <span className="muted">{teamNames.length} teams</span></div>
              <div className="team-chip-list">
                {teamNames.map(team => <span className="team-chip" key={team}>🏏 {team}</span>)}
              </div>
            </section>

            <section className="panel" id="fixtures-section">
              <div className="section-heading"><h2>Cricket Schedule</h2>
                <span className="muted">Demo fixtures</span></div>
              {matches.length ? <div className="fixture-list">
                {matches.map((item, index) => (
                  <button className="fixture-row" key={item.id || item.match_id || index}
                    onClick={() => selectMatch(item)}>
                    <div className="fixture-format"><strong>{getMatchFormat(item)}</strong>
                      <small>{getMatchStatus(item)}</small></div>
                    <div className="fixture-teams"><strong>{item.team1}</strong>
                      <span>vs</span><strong>{item.team2}</strong></div>
                    <span className="fixture-arrow">›</span>
                  </button>
                ))}
              </div> : <p className="muted">No fixtures available yet.</p>}
            </section>

            {match && (
              <section className="match-banner">
                <div className="match-heading">
                  <div><span className="eyebrow">CRICKET MATCH CENTRE</span>
                    <h2>{getMatchFormat(match)} MATCH</h2></div>
                  <span className={`status-pill ${
                    getMatchStatus(match) === 'COMPLETED' ? 'completed' : 'live'
                  }`}>{getMatchStatus(match)}</span>
                </div>
                <div className="teams">
                  <div className="team"><div className="team-icon">🏏</div>
                    <strong>{match.team1}</strong><div className="big-score">{getTeamScore(match, 1)}</div>
                    <small>{getTeamOvers(match, match.team1)} Overs · {getTeamStatus(match, match.team1)}</small>
                  </div>
                  <div className="vs">VS</div>
                  <div className="team"><div className="team-icon">🏏</div>
                    <strong>{match.team2}</strong><div className="big-score">{getTeamScore(match, 2)}</div>
                    <small>{getTeamOvers(match, match.team2)} Overs · {getTeamStatus(match, match.team2)}</small>
                  </div>
                </div>
                <div className="match-bottom">
                  <span>Batting <strong>{currentBattingTeam}</strong></span>
                  <span>Innings <strong>{currentInnings}</strong></span>
                  <span>Run Rate <strong>{match.run_rate ?? '—'}</strong></span>
                  <span>Status <strong>{match.status || 'LIVE'}</strong></span>
                </div>
                <button className="start-match-btn details-open-button"
                  onClick={() => selectMatch(match)}>Open Match Details →</button>
              </section>
            )}

            {match?.status === 'COMPLETED' && matchResult && (
              <section className="panel match-result">
                <div className="result-top"><span className="eyebrow">FULL TIME · MATCH RESULT</span>
                  <span className="trophy">🏆</span></div>
                <h2>{matchResult.winner ? `${matchResult.winner} WON!`
                  : matchResult.is_tie ? 'MATCH TIED' : 'MATCH DRAWN'}</h2>
                <p className="result-summary">{matchResult.summary || match.result_summary}</p>
                <div className="result-divider" /><h3>🏅 Match Awards</h3>
                {awardsLoading ? <p className="muted">Calculating performances...</p> : awards ? (
                  <div className="awards-grid">
                    <div className="award-card player-award"><span className="award-icon">🏆</span>
                      <small>PLAYER OF THE MATCH</small><strong>{awards.playerOfMatch?.name || 'Not available'}</strong>
                      <span className="award-detail">{awards.playerOfMatch
                        ? `${awards.playerOfMatch.runs} runs · ${awards.playerOfMatch.wickets} wickets`
                        : 'No player data'}</span><span className="demo-label">SIMULATED AWARD</span>
                    </div>
                    <div className="award-card"><span className="award-icon">🏏</span>
                      <small>TOP SCORER</small><strong>{awards.topScorer?.name || 'Not available'}</strong>
                      <span className="award-detail">{awards.topScorer
                        ? `${awards.topScorer.runs} runs · ${awards.topScorer.balls} balls`
                        : 'No batting data'}</span></div>
                    <div className="award-card"><span className="award-icon">🎯</span>
                      <small>BEST BOWLER</small><strong>{awards.bestBowler?.name || 'Not available'}</strong>
                      <span className="award-detail">{awards.bestBowler
                        ? `${awards.bestBowler.wickets} wickets · ${awards.bestBowler.runs} runs`
                        : 'No bowling data'}</span></div>
                  </div>
                ) : <p className="muted">Match award data is not available.</p>}
              </section>
            )}

            <section className="panel">
              <div className="section-heading"><h2>Live Commentary</h2>
                <button className="text-btn" onClick={() => setActiveTab('commentary')}>View All →</button></div>
              <div className="recent-balls">
                {!recentBalls.length && <p>Waiting for updates...</p>}
                {recentBalls.map((ball, index) => (
                  <div className={`ball-circle ${ball.wicket ? 'wicket' : ''}`}
                    key={ball.seq ?? index}>{ball.wicket ? 'W' : ball.runs ?? 0}</div>
                ))}
              </div>
              {latestBall && <p className="muted">Latest delivery: Ball {latestBall.seq}</p>}
            </section>

            <section className="panel" id="rankings-section">
              <div className="section-heading"><h2>🏆 Leaderboard</h2>
                <button className="text-btn" onClick={() => setActiveTab('stats')}>View All →</button></div>
              {leaderboard.slice(0, 3).map((item, index) => (
                <div className="leader-row" key={item.id || index}>
                  <strong>#{index + 1} {item.name || item.email || 'Player'}</strong>
                  <strong>{item.points ?? item.score ?? 0} pts</strong>
                </div>
              ))}
              {!leaderboard.length && <p>No leaderboard entries yet.</p>}
            </section>

            <section className="panel" id="news-section">
              <div className="section-heading"><h2>News & Commentary</h2></div>
              <p className="muted">Updates from your Krikbuzz simulation appear here. External cricket news is not connected yet.</p>
              <button className="secondary-btn" onClick={() => setActiveTab('commentary')}>Open Ball-by-Ball Commentary →</button>
            </section>

            <section className="panel match-controls">
              <div className="section-heading"><div><span className="eyebrow">MATCH CENTRE</span>
                <h2>Start a New Match</h2></div><span className="cricket-icon">🏏</span></div>
              <div className="format-options">
                {[
                  ['T20', '20 Overs'], ['ODI', '50 Overs'], ['TEST', 'Four innings demo'],
                ].map(([format, description]) => (
                  <button key={format} type="button"
                    className={matchFormat === format ? 'format-btn selected' : 'format-btn'}
                    onClick={() => setMatchFormat(format)} disabled={startingMatch}>
                    <strong>{format}</strong><small>{description}</small>
                  </button>
                ))}
              </div>
              <div className="team-selection-grid">
                <label><span>Team 1</span><select value={selectedTeam1}
                  onChange={e => changeTeam1(e.target.value)} disabled={startingMatch}>
                  {teams.map(team => <option key={team.name} value={team.name}>{team.flag} {team.name} ({team.category})</option>)}
                </select></label>
                <label><span>Team 2</span><select value={selectedTeam2}
                  onChange={e => changeTeam2(e.target.value)} disabled={startingMatch}>
                  {teams.map(team => <option key={team.name} value={team.name}>{team.flag} {team.name} ({team.category})</option>)}
                </select></label>
              </div>
              <div className="batting-first-select"><label htmlFor="batting-first-select">Who will bat first?</label>
                <select id="batting-first-select" value={battingFirst}
                  onChange={e => setBattingFirst(e.target.value)} disabled={startingMatch}>
                  <option value="team1">{selectedTeam1}</option>
                  <option value="team2">{selectedTeam2}</option>
                </select></div>
              <button className="start-match-btn" onClick={startMatch}
                disabled={startingMatch || selectedTeam1 === selectedTeam2}>
                {startingMatch ? 'Starting Match...' : `＋ Start ${matchFormat} Match`}
              </button>
              <p className="muted">Choose two different teams and select who bats first.</p>
              <p className="muted">Test mode is a simplified simulation, not a complete real-world Test engine.</p>
            </section>
          </>
        )}

        {activeTab === 'series' && (
  <section className="match-details-page">
    <button
      className="secondary-btn details-back-button"
      onClick={() => {
        setActiveTab('home');
        setSeriesCategory(null);
        window.scrollTo({ top: 0, behavior: 'smooth' });
      }}
    >
      ← Back to Home
    </button>

    {!seriesCategory ? (
      <section className="panel">
        <h2>Popular Series</h2>
        <p className="muted">
          Select a cricket category to explore.
        </p>
      </section>
    ) : (
      <>
        <section className="match-details-hero">
          <span className="eyebrow">KRIKBUZZ SERIES CENTRE</span>

          <h2>
            {seriesCategory.icon} {seriesCategory.title}
          </h2>

          <p className="muted">
            {seriesCategory.description}
          </p>

          <p className="muted">
            Explore competitions and available matches in this category.
          </p>
        </section>

        <section className="panel">
          <div className="section-heading">
            <h2>🏆 Popular Tournaments</h2>
          </div>

          <div className="series-grid">
            {seriesCategory.tournaments.map((tournament, index) => (
              <div className="series-card" key={tournament}>
                <span>🏆</span>

                <div>
                  <strong>{tournament}</strong>
                  <small>Competition</small>
                </div>

                <span className="series-arrow">›</span>
              </div>
            ))}
          </div>

          <p className="muted series-note">
            Tournament names are category references.
            Official fixtures and standings are not connected yet.
          </p>
        </section>

        <section className="panel">
          <div className="section-heading">
            <h2>🏏 Available Matches</h2>
            <span className="muted">
              {getSeriesMatches(seriesCategory).length} matches
            </span>
          </div>

          {getSeriesMatches(seriesCategory).length ? (
            <div className="fixture-list">
              {getSeriesMatches(seriesCategory).map((item, index) => (
                <button
                  className="fixture-row"
                  key={item.id || item.match_id || index}
                  onClick={() => selectMatch(item)}
                >
                  <div className="fixture-format">
                    <strong>{getMatchFormat(item)}</strong>
                    <small>{getMatchStatus(item)}</small>
                  </div>

                  <div className="fixture-teams">
                    <strong>{item.team1}</strong>
                    <span>vs</span>
                    <strong>{item.team2}</strong>
                  </div>

                  <span className="fixture-arrow">›</span>
                </button>
              ))}
            </div>
          ) : (
            <div className="empty-state">
              <span>🏏</span>

              <strong>No matches available</strong>

              <p>
                There are currently no matches in this category.
                You can create a demo match from the home page.
              </p>

              <button
                className="secondary-btn"
                onClick={() => {
                  setActiveTab('home');
                  setSeriesCategory(null);
                  window.scrollTo({ top: 0, behavior: 'smooth' });
                }}
              >
                Go to Home
              </button>
            </div>
          )}
        </section>
      </>
    )}
  </section>
)}

        {activeTab === 'match-details' && (
          <section className="match-details-page">
            <button className="secondary-btn details-back-button"
              onClick={() => setActiveTab('home')}>← Back to Home</button>

            {!match ? <section className="panel"><p>No match selected.</p></section> : (
              <>
                <section className="match-details-hero">
                  <div className="match-details-kicker">
                    <span>{getMatchFormat(match)} · MATCH CENTRE</span>
                    <span className={`status-pill ${
                      getMatchStatus(match) === 'COMPLETED' ? 'completed' : 'live'
                    }`}>{getMatchStatus(match)}</span>
                  </div>
                  <h2>{match.team1} <span>vs</span> {match.team2}</h2>
                  <div className="details-score-grid">
                    <div className="details-team-score">
                      <span>🏏 {match.team1}</span>
                      <strong>{getTeamScore(match, 1)}</strong>
                      <small>{getTeamOvers(match, match.team1)} overs</small>
                    </div>
                    <div className="details-team-score">
                      <span>🏏 {match.team2}</span>
                      <strong>{getTeamScore(match, 2)}</strong>
                      <small>{getTeamOvers(match, match.team2)} overs</small>
                    </div>
                  </div>
                  <p className="details-result">
                    {matchResult?.summary || match.result_summary ||
                      `${currentBattingTeam} batting · Innings ${currentInnings}`}
                  </p>
                  <div className="details-meta">
                    <span>Format: <strong>{getMatchFormat(match)}</strong></span>
                    <span>Innings: <strong>{currentInnings}</strong></span>
                    <span>Run rate: <strong>{match.run_rate ?? '—'}</strong></span>
                  </div>
                </section>

                <div className="match-details-tabs" role="tablist">
                  {[
                    ['summary', 'Summary'],
                    ['scorecard', 'Scorecard'],
                    ['discussions', 'Discussions'],
                    ['series-stats', 'Series Stats'],
                    ['news', 'News'],
                  ].map(([id, label]) => (
                    <button key={id} role="tab"
                      aria-selected={matchDetailsTab === id}
                      className={matchDetailsTab === id ? 'active' : ''}
                      onClick={() => setMatchDetailsTab(id)}>{label}</button>
                  ))}
                </div>

                {matchDetailsTab === 'summary' && (
                  <>
                    <section className="panel">
                      <div className="section-heading"><h2>Match Summary</h2>
                        <span className="demo-label">SIMULATION</span></div>
                      {matchResult ? (
                        <>
                          <h2 className="details-winner">
                            {matchResult.winner ? `${matchResult.winner} won` :
                              matchResult.is_tie ? 'Match tied' : 'Match drawn'}
                          </h2>
                          <p className="result-summary">{matchResult.summary || match.result_summary}</p>
                        </>
                      ) : <p className="muted">Match is in progress. Follow the live score and commentary below.</p>}
                      <div className="details-summary-grid">
                        <div><small>Currently batting</small><strong>{currentBattingTeam}</strong></div>
                        <div><small>Current innings</small><strong>{currentInnings}</strong></div>
                        <div><small>Overs</small><strong>{match.overs ?? '0.0'}</strong></div>
                        <div><small>Run rate</small><strong>{match.run_rate ?? '—'}</strong></div>
                      </div>
                    </section>

                    <section className="panel">
                      <h2>Innings Summary</h2>
                      <div className="innings-summary">
                        {(match.innings_scores || []).length ? match.innings_scores.map((item, index) => (
                          <div className="innings-row" key={item.innings || index}>
                            <div><strong>{item.batting_team || inningsTeam(Number(item.innings))}</strong>
                              <small>Innings {item.innings}</small></div>
                            <strong className="innings-score">{item.runs ?? item.score ?? 0}/{item.wickets ?? 0}</strong>
                            <span>{item.overs ?? '0.0'} overs</span>
                          </div>
                        )) : <p className="muted">Innings summary will appear as innings are recorded.</p>}
                      </div>
                    </section>

                    {getMatchStatus(match) === 'COMPLETED' && awards && (
                      <section className="panel">
                        <h2>🏅 Match Awards</h2>
                        <div className="awards-grid">
                          <div className="award-card player-award"><span className="award-icon">🏆</span>
                            <small>PLAYER OF THE MATCH</small>
                            <strong>{awards.playerOfMatch?.name || 'Not available'}</strong>
                            <span className="award-detail">{awards.playerOfMatch
                              ? `${awards.playerOfMatch.runs} runs · ${awards.playerOfMatch.wickets} wickets`
                              : 'No player data'}</span></div>
                          <div className="award-card"><span className="award-icon">🏏</span>
                            <small>TOP SCORER</small><strong>{awards.topScorer?.name || '—'}</strong>
                            <span className="award-detail">{awards.topScorer?.runs ?? 0} runs</span></div>
                          <div className="award-card"><span className="award-icon">🎯</span>
                            <small>BEST BOWLER</small><strong>{awards.bestBowler?.name || '—'}</strong>
                            <span className="award-detail">{awards.bestBowler?.wickets ?? 0} wickets</span></div>
                        </div>
                      </section>
                    )}

                    <section className="panel">
                      <div className="section-heading"><h2>Recent Commentary</h2>
                        <button className="text-btn" onClick={() => setMatchDetailsTab('news')}>View all →</button></div>
                      {[...safeBalls].slice(-5).reverse().map((ball, index) => (
                        <div className="ball-item" key={ball.seq ?? index}>
                          <strong>Innings {ball.innings} · Over {ball.over}.{ball.ball}</strong>
                          <p>{ball.wicket ? '🔴 WICKET' : `${ball.runs ?? 0} runs`}</p>
                          <p>{ball.commentary || 'Delivery completed'}</p>
                        </div>
                      ))}
                      {!safeBalls.length && <p className="muted">Waiting for ball-by-ball updates.</p>}
                    </section>
                  </>
                )}

                {matchDetailsTab === 'scorecard' && (
                  <>
                    <section className="panel">
                      <div className="section-heading"><h2>Full Scorecard</h2>
                        <button className="text-btn" onClick={() => loadScorecard(matchId, selectedInnings)}>↻ Refresh</button></div>
                      <div className="format-options innings-tabs">
                        {Array.from({ length: inningsCount }, (_, index) => index + 1).map(innings => (
                          <button key={innings}
                            className={selectedInnings === innings ? 'format-btn selected' : 'format-btn'}
                            onClick={() => {
                              setSelectedInnings(innings);
                              loadScorecard(matchId, innings);
                            }}>Innings {innings}</button>
                        ))}
                      </div>
                      {scorecard ? (
                        <>
                          <p className="muted">{scorecard.batting_team || inningsTeam(selectedInnings)} · Innings {scorecard.innings}</p>
                          <div className="scorecard-hero">
                            <strong>{scorecard.score}/{scorecard.wickets}</strong>
                            <span>{scorecard.overs} Overs</span>
                            <span>RR {scorecard.run_rate ?? '—'}</span>
                          </div>
                          <div className="stats-grid">
                            <div className="stat-box"><strong>{scorecard.score}/{scorecard.wickets}</strong><span>Score</span></div>
                            <div className="stat-box"><strong>{scorecard.overs}</strong><span>Overs</span></div>
                            <div className="stat-box"><strong>{scorecard.run_rate ?? '—'}</strong><span>Run Rate</span></div>
                            <div className="stat-box"><strong>{scorecard.extras ?? 0}</strong><span>Extras</span></div>
                          </div>
                        </>
                      ) : <p className="muted">Loading scorecard or no data for this innings.</p>}
                    </section>
                    {renderScorecardPanels()}
                  </>
                )}

                {matchDetailsTab === 'discussions' && (
                  <section className="panel">
                    <h2>💬 Match Discussions</h2>
                    <p className="muted">Join the discussion about this match.</p>
                    <div className="chat-messages">
                      {chat.map((item, index) => (
                        <p className="chat-message" key={index}>
                          {typeof item === 'string' ? item : item.text || item.message || 'Message sent'}
                        </p>
                      ))}
                      {!chat.length && <p className="muted">No messages in this session yet. Start the conversation.</p>}
                    </div>
                    <form onSubmit={sendChat}>
                      <input placeholder="Write a message..." value={message}
                        onChange={e => setMessage(e.target.value)} />
                      <button type="submit" disabled={!token || !message.trim()}>Send Message</button>
                    </form>
                    {!token && <p className="muted">Login to participate in discussions.</p>}
                    <div className="details-divider" />
                    <h2>🤖 Ask the Match</h2>
                    <form onSubmit={askMatch}>
                      <input placeholder="Ask a question about this match..."
                        value={question} onChange={e => setQuestion(e.target.value)} />
                      <button type="submit" disabled={!token || !question.trim()}>Ask</button>
                    </form>
                    {answer && <p className="answer">{answer}</p>}
                  </section>
                )}

                {matchDetailsTab === 'series-stats' && (
                  <>
                    <section className="panel">
                      <h2>📊 Match Statistics</h2>
                      <div className="stats-grid">
                        <div className="stat-box"><strong>{match.runs ?? 0}</strong><span>Current innings runs</span></div>
                        <div className="stat-box"><strong>{match.wickets ?? 0}</strong><span>Wickets</span></div>
                        <div className="stat-box"><strong>{match.overs ?? '0.0'}</strong><span>Overs</span></div>
                        <div className="stat-box"><strong>{match.run_rate ?? '—'}</strong><span>Run rate</span></div>
                      </div>
                      <p className="muted">These are simulated match statistics, not official tournament statistics.</p>
                    </section>
                    <section className="panel">
                      <h2>🏆 Leaderboard</h2>
                      {leaderboard.map((item, index) => (
                        <div className="leader-row" key={item.id || index}>
                          <strong>#{index + 1} {item.name || item.email || 'Player'}</strong>
                          <strong>{item.points ?? item.score ?? 0} points</strong>
                        </div>
                      ))}
                      {!leaderboard.length && <p className="muted">No leaderboard entries yet.</p>}
                    </section>
                    {awards && (
                      <section className="panel">
                        <h2>Top Match Performances</h2>
                        <div className="leader-row"><strong>Top scorer</strong>
                          <strong>{awards.topScorer?.name || '—'} · {awards.topScorer?.runs ?? 0}</strong></div>
                        <div className="leader-row"><strong>Best bowler</strong>
                          <strong>{awards.bestBowler?.name || '—'} · {awards.bestBowler?.wickets ?? 0} W</strong></div>
                      </section>
                    )}
                  </>
                )}

                {matchDetailsTab === 'news' && (
                  <section className="panel">
                    <div className="section-heading"><h2>📰 Match News & Updates</h2>
                      <span className="demo-label">SIMULATION FEED</span></div>
                    <p className="muted">This feed displays updates generated by your match simulator. External cricket news is not connected.</p>
                    {[...safeBalls].reverse().map((ball, index) => (
                      <div className="ball-item" key={ball.seq ?? index}>
                        <strong>Innings {ball.innings} · Over {ball.over}.{ball.ball}</strong>
                        <p>{ball.wicket ? '🔴 WICKET' : `${ball.runs ?? 0} runs`}</p>
                        <p>{ball.commentary || 'Delivery completed'}</p>
                      </div>
                    ))}
                    {!safeBalls.length && <p className="muted">No match updates available yet.</p>}
                  </section>
                )}
              </>
            )}
          </section>
        )}

        {activeTab === 'scorecard' && (
          <>
            <section className="panel">
              <div className="section-heading"><h2>🏏 Innings Scorecard</h2>
                <button className="text-btn" onClick={() => loadScorecard(matchId, selectedInnings)}>↻ Refresh</button></div>
              <div className="format-options innings-tabs">
                {Array.from({ length: inningsCount }, (_, index) => index + 1).map(innings => (
                  <button key={innings}
                    className={selectedInnings === innings ? 'format-btn selected' : 'format-btn'}
                    onClick={() => { setSelectedInnings(innings); loadScorecard(matchId, innings); }}>
                    Innings {innings}
                  </button>
                ))}
              </div>
              {scorecard ? <><p className="muted">{scorecard.batting_team || 'Batting team'} · Innings {scorecard.innings}</p>
                <div className="scorecard-hero"><strong>{scorecard.score}/{scorecard.wickets}</strong>
                  <span>{scorecard.overs} Overs</span><span>RR {scorecard.run_rate}</span></div>
                <div className="stats-grid">
                  <div className="stat-box"><strong>{scorecard.score}/{scorecard.wickets}</strong><span>Score</span></div>
                  <div className="stat-box"><strong>{scorecard.overs}</strong><span>Overs</span></div>
                  <div className="stat-box"><strong>{scorecard.run_rate}</strong><span>Run Rate</span></div>
                  <div className="stat-box"><strong>{scorecard.extras}</strong><span>Extras</span></div>
                </div></> : <p>Loading scorecard...</p>}
            </section>
            {renderScorecardPanels()}
          </>
        )}

        {activeTab === 'commentary' && (
          <section className="panel"><h2>🏏 Ball-by-Ball Commentary</h2>
            {[...safeBalls].reverse().map((ball, index) => (
              <div className="ball-item" key={ball.seq ?? index}>
                <strong>Innings {ball.innings} · Over {ball.over}.{ball.ball}</strong>
                <p>{ball.wicket ? '🔴 WICKET' : `${ball.runs ?? 0} runs`}</p>
                <p>{ball.commentary || 'Delivery completed'}</p>
              </div>
            ))}
            {!safeBalls.length && <p>Waiting for ball updates...</p>}
          </section>
        )}

        {activeTab === 'predictions' && (
          <>
            <section className="panel"><h2>🎯 Match Prediction</h2>
              <p>Predict the runs scored in the upcoming over.</p>
              <p className="muted">Current innings: {currentInnings}</p>
              <form onSubmit={submitPrediction}>
                <select value={bucket} onChange={e => setBucket(e.target.value)}>
                  <option value="0-5">0–5 runs</option><option value="6-10">6–10 runs</option>
                  <option value="11+">11+ runs</option>
                </select>
                <button type="submit" disabled={!token || !matchId || predictionLoading}>
                  {predictionLoading ? 'Submitting...' : 'Submit Prediction'}
                </button>
              </form>
              {!token && <p>Login to submit your prediction.</p>}
            </section>
            <section className="panel"><h2>🏆 Leaderboard</h2>
              {leaderboard.map((item, index) => <div className="leader-row" key={item.id || index}>
                <strong>#{index + 1} {item.name || item.email || 'Player'}</strong>
                <strong>{item.points ?? item.score ?? 0} points</strong></div>)}
            </section>
          </>
        )}

        {activeTab === 'chat' && (
          <>
            <section className="panel"><h2>💬 Match Chat</h2>
              <div className="chat-messages">{chat.map((item, index) => (
                <p className="chat-message" key={index}>
                  {typeof item === 'string' ? item : item.text || item.message || 'Message sent'}
                </p>))}</div>
              <form onSubmit={sendChat}>
                <input placeholder="Write a message..." value={message}
                  onChange={e => setMessage(e.target.value)} />
                <button type="submit" disabled={!token || !message.trim()}>Send</button>
              </form>
              {!token && <p>Login to chat.</p>}
            </section>
            <section className="panel"><h2>🤖 Ask the Match</h2>
              <form onSubmit={askMatch}>
                <input placeholder="Ask about this match..." value={question}
                  onChange={e => setQuestion(e.target.value)} />
                <button type="submit" disabled={!token || !matchId || !question.trim()}>Ask</button>
              </form>
              {answer && <p className="answer">{answer}</p>}
            </section>
          </>
        )}

        {activeTab === 'stats' && (
          <>
            <section className="panel" id="stats-section"><h2>📊 Match Statistics</h2>
              {match && <div className="stats-grid">
                <div className="stat-box"><strong>{match.runs ?? 0}</strong><span>Current Innings Runs</span></div>
                <div className="stat-box"><strong>{match.wickets ?? 0}</strong><span>Wickets</span></div>
                <div className="stat-box"><strong>{match.overs ?? '0.0'}</strong><span>Overs</span></div>
                <div className="stat-box"><strong>{match.run_rate ?? '—'}</strong><span>Run Rate</span></div>
              </div>}
            </section>
            <section className="panel"><h2>🏆 Full Leaderboard</h2>
              {leaderboard.map((item, index) => <div className="leader-row" key={item.id || index}>
                <strong>#{index + 1} {item.name || item.email || 'Player'}</strong>
                <strong>{item.points ?? item.score ?? 0} points</strong></div>)}
            </section>
            <section className="panel"><h2>🤖 Ask the Match</h2>
              <form onSubmit={askMatch}>
                <input placeholder="Ask about this match..." value={question}
                  onChange={e => setQuestion(e.target.value)} />
                <button type="submit" disabled={!token || !matchId || !question.trim()}>Ask</button>
              </form>
              {answer && <p className="answer">{answer}</p>}
            </section>
          </>
        )}
      </main>

      <nav className="bottom-nav">
        {[
          ['home', '⌂', 'Home'],
          ['scorecard', '▤', 'Scorecard'],
          ['commentary', '🏏', 'Live'],
          ['predictions', '◎', 'Predict'],
          ['chat', '☏', 'Chat'],
          ['stats', '▥', 'Stats'],
        ].map(([id, icon, label]) => (
          <button key={id} className={activeTab === id ? 'nav-item active' : 'nav-item'}
            onClick={() => { setActiveTab(id); window.scrollTo({ top: 0, behavior: 'smooth' }); }}>
            <span>{icon}</span><small>{label}</small>
          </button>
        ))}
      </nav>

      <footer>Krikbuzz Live · Cricket Simulation Demo</footer>
    </div>
  );
}