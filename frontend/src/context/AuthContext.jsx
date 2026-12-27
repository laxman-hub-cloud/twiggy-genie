import { createContext, useContext, useState } from "react";
import api from "../services/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(
    localStorage.getItem("token")
  );

  const login = async (email, password) => {
    const res = await api.post("/api/login", {
      email,
      password,
    });

    const jwt = res.data.token || res.data.access_token;

    if (!jwt) {
      throw new Error("Token not received");
    }

    localStorage.setItem("token", jwt);
    setToken(jwt);
  };

  const signup = async (data) => {
    return await api.post("/api/signup", data);
  };

  const logout = () => {
    localStorage.removeItem("token");
    setToken(null);
  };

  return (
    <AuthContext.Provider
      value={{ token, login, signup, logout }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}