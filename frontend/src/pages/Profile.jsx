import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import {
  ArrowLeft,
  User,
  Save,
  ShieldCheck,
} from "lucide-react";

import api from "../services/api";
import "../profile.css";

const diets = [
  { value: "veg", label: "🥗 Vegetarian" },
  { value: "nonveg", label: "🍗 Non-Vegetarian" },
  { value: "eggetarian", label: "🥚 Eggetarian" },
  { value: "jain", label: "🌱 Jain" },
];

const allergies = [
  "peanut",
  "tree_nut",
  "dairy",
  "gluten",
  "soy",
  "egg",
  "fish",
  "shellfish",
  "sesame",
];

const cities = [
  "Hyderabad",
  "Bengaluru",
  "Mumbai",
  "Delhi",
  "Chennai",
  "Pune",
];

export default function Profile() {
  const navigate = useNavigate();

  const [form, setForm] = useState({
    diet: "veg",
    allergens: [],
    city: "Hyderabad",
    budget: 500,
    address: "",
  });

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    const loadProfile = async () => {
      try {
        const res = await api.get("/api/profile");

        const p =
          res.data.profile ||
          res.data.user?.profile ||
          res.data;

        setForm((prev) => ({
          ...prev,
          ...p,
          allergens: p.allergens || [],
        }));
      } catch {
        setError("Unable to load profile.");
      } finally {
        setLoading(false);
      }
    };

    loadProfile();
  }, []);

  const change = (e) => {
    const { name, value } = e.target;

    setForm((prev) => ({
      ...prev,
      [name]: value,
    }));

    setSuccess("");
  };

  const toggleAllergy = (allergy) => {
    setForm((prev) => ({
      ...prev,
      allergens: prev.allergens.includes(allergy)
        ? prev.allergens.filter((a) => a !== allergy)
        : [...prev.allergens, allergy],
    }));

    setSuccess("");
  };

  const saveProfile = async (e) => {
    e.preventDefault();

    setSaving(true);
    setError("");
    setSuccess("");

    try {
      await api.put("/api/profile", {
        diet: form.diet,
        allergens: form.allergens,
        city: form.city,
        budget: Number(form.budget),
        address: form.address,
        lat: form.lat ?? null,
        lng: form.lng ?? null,
      });

      setSuccess("Profile updated successfully!");
    } catch (err) {
      const detail = err.response?.data?.detail;

      setError(
        typeof detail === "string"
          ? detail
          : Array.isArray(detail)
          ? detail.map((x) => x.msg).join(", ")
          : "Unable to update profile."
      );
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="profile-page">
        Loading profile...
      </div>
    );
  }

  return (
    <div className="profile-page">
      <div className="profile-card">

        <button
          className="back-btn"
          onClick={() => navigate("/chat")}
        >
          <ArrowLeft size={18} />
          Back to Chat
        </button>

        <div className="profile-heading">
          <div className="profile-icon">
            <User size={30} />
          </div>

          <div>
            <h2>My Profile</h2>
            <p>Personalize your food experience</p>
          </div>
        </div>

        {error && (
          <div className="error">{error}</div>
        )}

        {success && (
          <div className="profile-success">
            {success}
          </div>
        )}

        <form onSubmit={saveProfile}>

          <label>Dietary preference</label>

          <div className="diet-grid">
            {diets.map((diet) => (
              <button
                key={diet.value}
                type="button"
                className={`diet-option ${
                  form.diet === diet.value
                    ? "selected"
                    : ""
                }`}
                onClick={() =>
                  setForm((prev) => ({
                    ...prev,
                    diet: diet.value,
                  }))
                }
              >
                {diet.label}
              </button>
            ))}
          </div>

          <label>Food allergies</label>

          <div className="allergy-grid">
            {allergies.map((allergy) => (
              <label
                key={allergy}
                className="allergy-option"
              >
                <input
                  type="checkbox"
                  checked={form.allergens.includes(allergy)}
                  onChange={() => toggleAllergy(allergy)}
                />

                {allergy.replaceAll("_", " ")}
              </label>
            ))}
          </div>

          <div className="safety-note">
            <ShieldCheck size={22} />

            <span>
              Genie filters dishes using your dietary
              preferences and recorded allergens.
              Always verify severe allergies with
              the restaurant.
            </span>
          </div>

          <label>City</label>

          <select
            name="city"
            value={form.city}
            onChange={(e) => {
              setForm((prev) => ({
                ...prev,
                city: e.target.value,
                lat: null,
                lng: null,
              }));
            }}
          >
            {cities.map((city) => (
              <option key={city} value={city}>
                {city}
              </option>
            ))}
          </select>

          <label>Order budget (₹)</label>

          <input
            type="number"
            name="budget"
            min="1"
            value={form.budget}
            onChange={change}
            required
          />

          <label>Delivery address</label>

          <textarea
            name="address"
            value={form.address}
            onChange={(e) => {
              setForm((prev) => ({
                ...prev,
                address: e.target.value,
                lat: null,
                lng: null,
              }));
            }}
            placeholder="Enter your complete address"
            rows={4}
          />

          <button
            className="primary-btn save-btn"
            disabled={saving}
          >
            <Save size={19} />

            {saving
              ? "Saving..."
              : "Save Preferences"}
          </button>

        </form>
      </div>
    </div>
  );
}