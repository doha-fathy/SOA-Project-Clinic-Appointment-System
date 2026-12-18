package com.medibook.util;

import com.medibook.config.Config;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;

import java.io.IOException;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.Map;

public final class Web {
    private Web() {}

    public static void showError(HttpServletRequest req, HttpServletResponse resp, ApiResponse r)
            throws ServletException, IOException {
        showError(req, resp, r.getStatus(), r.errorMessage());
    }

    public static void showError(HttpServletRequest req, HttpServletResponse resp, int status, String message)
            throws ServletException, IOException {
        req.setAttribute("errorStatus", status);
        req.setAttribute("errorMessage", message);
        req.getRequestDispatcher("/WEB-INF/views/error.jsp").forward(req, resp);
    }

    public static int patientId(HttpServletRequest req) {
        HttpSession s = req.getSession(false);
        Object id = s == null ? null : s.getAttribute("patient_id");
        return id instanceof Integer ? (Integer) id : -1;
    }

    public static Integer positiveInt(String s) {
        if (s == null) return null;
        try {
            int v = Integer.parseInt(s.trim());
            return v > 0 ? v : null;
        } catch (NumberFormatException e) {
            return null;
        }
    }

    public static boolean isDate(String s) {
        return s != null && s.matches("\\d{4}-\\d{2}-\\d{2}");
    }

    public static String enc(String s) {
        return URLEncoder.encode(s, StandardCharsets.UTF_8);
    }

    public static Integer asInt(Object o) {
        return o instanceof Number ? ((Number) o).intValue() : null;
    }

    public static Map<String, Object> loadOwnAppointment(HttpServletRequest req, HttpServletResponse resp,
                                                         int appointmentId) throws ServletException, IOException {
        ApiResponse a = ApiClient.get(Config.appointmentUrl() + "/api/appointments/" + appointmentId);
        if (!a.isOk()) {
            showError(req, resp, a);
            return null;
        }
        Integer owner = asInt(a.map().get("patient_id"));
        if (owner == null || owner.intValue() != patientId(req)) {
            showError(req, resp, 404, "Appointment not found.");
            return null;
        }
        return a.map();
    }
}
