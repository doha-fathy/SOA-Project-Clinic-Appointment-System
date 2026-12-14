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
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@WebServlet("/my-appointments")
public class MyAppointmentsServlet extends HttpServlet {
    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        ApiResponse r = ApiClient.get(Config.patientUrl() + "/api/patients/" + Web.patientId(req) + "/appointments");
        if (!r.isOk()) {
            Web.showError(req, resp, r);
            return;
        }

        Lookups lookups = new Lookups();
        List<Map<String, Object>> rows = new ArrayList<>();
        for (Map<String, Object> a : r.list("appointments")) {
            Map<String, Object> row = new LinkedHashMap<>(a);

            Integer doctorId = Web.asInt(a.get("doctor_id"));
            if (doctorId != null) {
                ApiResponse d = lookups.doctor(doctorId);
                if (!d.isOk()) { Web.showError(req, resp, d); return; }
                row.put("doctor_name", d.map().get("name"));
                row.put("room", d.map().get("room"));
            }
            Integer slotId = Web.asInt(a.get("slot_id"));
            if (slotId != null) {
                ApiResponse s = lookups.slot(slotId);
                if (!s.isOk()) { Web.showError(req, resp, s); return; }
                row.put("slot_date", s.map().get("slot_date"));
                row.put("start_time", s.map().get("start_time"));
            }
            rows.add(row);
        }
        req.setAttribute("appointments", rows);
        req.getRequestDispatcher("/WEB-INF/views/my-appointments.jsp").forward(req, resp);
    }
}
