import { useState } from 'react';
import axios from 'axios';
import { Bar } from 'react-chartjs-2';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip,
  Legend,
} from 'chart.js';

ChartJS.register(CategoryScale, LinearScale, BarElement, Title, Tooltip, Legend);

export default function Home() {
  const [repoUrl, setRepoUrl] = useState('');
  const [commitHash, setCommitHash] = useState('');
  const [loading, setLoading] = useState(false);
  const [analysis, setAnalysis] = useState(null);
  const [error, setError] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    setAnalysis(null);
    try {
      const resp = await axios.post('/api/analyze', {
        repo_url: repoUrl,
        commit_hash: commitHash || null,
      });
      setAnalysis(resp.data);
    } catch (err) {
      console.error(err);
      setError(err.response?.data?.detail || 'Unexpected error occurred');
    } finally {
      setLoading(false);
    }
  };

  // Prepare chart data from analysis
  const chartData = analysis
    ? {
        labels: analysis.results.map((r) => r.agent_name),
        datasets: [
          {
            label: 'Agent Score',
            data: analysis.results.map((r) => r.score),
            backgroundColor: 'rgba(59, 130, 246, 0.5)',
            borderColor: 'rgba(59, 130, 246, 1)',
            borderWidth: 1,
          },
        ],
      }
    : null;

  return (
    <div className="container mx-auto px-4 py-10">
      <h1 className="text-3xl font-bold mb-6 text-center">AI Code Review Squad</h1>
      <form
        onSubmit={handleSubmit}
        className="bg-white shadow-md rounded px-8 pt-6 pb-8 mb-8 w-full max-w-2xl mx-auto"
      >
        <div className="mb-4">
          <label className="block text-gray-700 text-sm font-bold mb-2" htmlFor="repoUrl">
            GitHub Repository URL
          </label>
          <input
            id="repoUrl"
            type="url"
            required
            value={repoUrl}
            onChange={(e) => setRepoUrl(e.target.value)}
            placeholder="https://github.com/username/repo"
            className="shadow appearance-none border rounded w-full py-2 px-3 text-gray-700 leading-tight focus:outline-none focus:shadow-outline"
          />
        </div>
        <div className="mb-6">
          <label className="block text-gray-700 text-sm font-bold mb-2" htmlFor="commitHash">
            Commit Hash (optional)
          </label>
          <input
            id="commitHash"
            type="text"
            value={commitHash}
            onChange={(e) => setCommitHash(e.target.value)}
            placeholder="latest"
            className="shadow appearance-none border rounded w-full py-2 px-3 text-gray-700 leading-tight focus:outline-none focus:shadow-outline"
          />
        </div>
        <div className="flex items-center justify-between">
          <button
            type="submit"
            className="bg-blue-500 hover:bg-blue-700 text-white font-bold py-2 px-4 rounded focus:outline-none focus:shadow-outline"
            disabled={loading}
          >
            {loading ? 'Analyzing...' : 'Analyze'}
          </button>
        </div>
      </form>
      {error && <p className="text-red-500 text-center mb-4">{error}</p>}
      {analysis && (
        <div className="bg-white shadow-md rounded px-8 pt-6 pb-8 mb-4 w-full max-w-4xl mx-auto">
          <h2 className="text-2xl font-semibold mb-4">Analysis Results</h2>
          <p className="mb-4 font-medium">{analysis.summary}</p>
          {chartData && (
            <div className="mb-6">
              <Bar
                data={chartData}
                options={{
                  responsive: true,
                  scales: {
                    y: {
                      beginAtZero: true,
                      max: 1,
                    },
                  },
                }}
              />
            </div>
          )}
          <div>
            {analysis.results.map((result) => (
              <div key={result.agent_name} className="mb-4 p-4 border rounded">
                <h3 className="text-xl font-semibold mb-2 capitalize">
                  {result.agent_name} Agent - {result.passed ? (
                    <span className="text-green-600">Passed</span>
                  ) : (
                    <span className="text-red-600">Failed</span>
                  )}
                </h3>
                <p className="font-medium">Score: {result.score}</p>
                <ul className="list-disc ml-5 mt-2 text-gray-700">
                  {result.messages.map((msg, idx) => (
                    <li key={idx}>{msg}</li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}