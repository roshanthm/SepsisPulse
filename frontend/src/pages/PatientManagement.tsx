import { AlertCircle, Plus } from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { api, type Patient } from "../api/client";

export function PatientManagement() {
  const [patients, setPatients] = useState<Patient[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [age, setAge] = useState("");
  const [gender, setGender] = useState("1");
  const [hospAdmTime, setHospAdmTime] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const loadPatients = () => {
    setLoading(true);
    api
      .listPatients()
      .then((res) => {
        setPatients(res.patients);
        setError(null);
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : "Failed to load patients");
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadPatients();
  }, []);

  const handleCreate = async (e: FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      await api.createPatient({
        age: age ? Number(age) : null,
        gender: gender !== "" ? Number(gender) : null,
        hosp_adm_time: hospAdmTime ? Number(hospAdmTime) : null,
      });
      setAge("");
      setHospAdmTime("");
      loadPatients();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create patient");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">Patient Management</h1>
        <p className="text-sm text-slate-500">
          Register ICU patients and inspect stored clinical records.
        </p>
      </div>

      {error && (
        <div className="flex items-start gap-3 rounded-lg border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
          <AlertCircle className="h-5 w-5 shrink-0 text-rose-600" />
          <div>{error}</div>
        </div>
      )}

      <form
        onSubmit={handleCreate}
        className="rounded-xl border border-slate-200 bg-white p-5 space-y-4"
      >
        <h2 className="text-sm font-semibold text-slate-900">Register New Patient</h2>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Age (years)</label>
            <input
              type="number"
              step="0.1"
              value={age}
              onChange={(e) => setAge(e.target.value)}
              placeholder="e.g. 64"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Gender</label>
            <select
              value={gender}
              onChange={(e) => setGender(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
            >
              <option value="1">Male (1)</option>
              <option value="0">Female (0)</option>
              <option value="">Unspecified</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">
              Hosp Adm Time (hrs)
            </label>
            <input
              type="number"
              step="0.1"
              value={hospAdmTime}
              onChange={(e) => setHospAdmTime(e.target.value)}
              placeholder="e.g. -2.5"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
            />
          </div>
        </div>
        <button
          type="submit"
          disabled={submitting}
          className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800 disabled:opacity-50"
        >
          <Plus className="h-4 w-4" />
          {submitting ? "Creating..." : "Create Patient"}
        </button>
      </form>

      <div className="rounded-xl border border-slate-200 bg-white overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
          <h2 className="text-sm font-semibold text-slate-900">Patient Registry</h2>
          <span className="text-xs text-slate-500">{patients.length} patients</span>
        </div>

        {loading ? (
          <div className="p-8 text-center text-sm text-slate-500">Loading patients...</div>
        ) : patients.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-500">
            No patients found. Create one above to begin.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="px-5 py-3 font-medium">Patient ID</th>
                  <th className="px-5 py-3 font-medium">Age</th>
                  <th className="px-5 py-3 font-medium">Gender</th>
                  <th className="px-5 py-3 font-medium">Hosp Adm Time</th>
                  <th className="px-5 py-3 font-medium text-right">Detail</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {patients.map((p) => (
                  <tr key={p.patient_id} className="hover:bg-slate-50">
                    <td className="px-5 py-3 font-mono text-xs text-slate-900">{p.patient_id}</td>
                    <td className="px-5 py-3 text-slate-700">{p.age ?? "—"}</td>
                    <td className="px-5 py-3 text-slate-700">
                      {p.gender === 1 ? "Male (1)" : p.gender === 0 ? "Female (0)" : "—"}
                    </td>
                    <td className="px-5 py-3 text-slate-700">{p.hosp_adm_time ?? "—"}</td>
                    <td className="px-5 py-3 text-right">
                      <Link
                        to={`/patients/${encodeURIComponent(p.patient_id)}`}
                        className="text-xs font-medium text-slate-900 hover:underline"
                      >
                        View →
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
