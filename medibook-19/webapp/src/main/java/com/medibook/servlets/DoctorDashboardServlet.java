package com.medibook.servlets;

import com.medibook.config.Config;
import com.medibook.util.ApiClient;
import com.medibook.util.ApiResponse;
import com.medibook.util.Lookups;
import com.medibook.util.Web;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.*;

import java.io.IOException;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@WebServlet("/doctor-dashboard")
public class DoctorDashboardServlet extends HttpServlet {
    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        ApiResponse all = ApiClient.get(Config.doctorUrl() + "/api/doctors");
        if (!all.isOk()) {
            Web.showError(req, resp, all);
            return;
        }
        req.setAttribute("doctors", all.list());

        Integer doctorId = Web.positiveInt(req.getParameter("doctor_id"));
        String date = req.getParameter("date") == null ? "" : req.getParameter("date").trim();
        boolean validDate = Web.isDate(date);
        req.setAttribute("selectedDate", validDate ? date : "");
        if (doctorId != null) req.setAttribute("selectedDoctorId", doctorId);

        boolean submitted = req.getParameter("doctor_id") != null || req.getParameter("date") != null;
        if (doctorId == null || !validDate) {
            if (submitted) req.setAttribute("formError", "Choose a doctor and a date.");
            req.getRequestDispatcher("/WEB-INF/views/doctor.jsp").forward(req, resp);
            return;
        }

        ApiResponse doctor = ApiClient.get(Config.doctorUrl() + "/api/doctors/" + doctorId);
        if (!doctor.isOk()) {
            Web.showError(req, resp, doctor);
            return;
        }
        ApiResponse r = ApiClient.get(Config.appointmentUrl()
                + "/api/appointments?doctor_id=" + doctorId + "&date=" + Web.enc(date));
        if (!r.isOk()) {
            Web.showError(req, resp, r);
            return;
        }

        Lookups lookups = new Lookups();
        List<Map<String, Object>> rows = new ArrayList<>();
        for (Map<String, Object> a : r.list("appointments")) {
            Map<String, Object> row = new LinkedHashMap<>(a);

            Integer patientId = Web.asInt(a.get("patient_id"));
            if (a.get("patient_name") == null && patientId != null) {
                ApiResponse p = lookups.patient(patientId);
                if (!p.isOk()) { Web.showError(req, resp, p); return; }
                row.put("patient_name", p.map().get("name"));
            }
            Integer slotId = Web.asInt(a.get("slot_id"));
            if ((a.get("slot_date") == null || a.get("start_time") == null) && slotId != null) {
                ApiResponse s = lookups.slot(slotId);
                if (!s.isOk()) { Web.showError(req, resp, s); return; }
                row.put("slot_date", s.map().get("slot_date"));
                row.put("start_time", s.map().get("start_time"));
            }
            rows.add(row);
        }
        rows.sort(Comparator.comparing(m -> String.valueOf(m.get("start_time"))));

        req.setAttribute("selectedDoctor", doctor.map());
        req.setAttribute("appointments", rows);
        req.setAttribute("searched", true);
        req.getRequestDispatcher("/WEB-INF/views/doctor.jsp").forward(req, resp);
    }
}
