package com.medibook.servlets;

import com.medibook.config.Config;
import com.medibook.util.ApiClient;
import com.medibook.util.ApiResponse;
import com.medibook.util.Web;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.*;

import java.io.IOException;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@WebServlet("/slots")
public class SlotServlet extends HttpServlet {
    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        Integer doctorId = Web.positiveInt(req.getParameter("doctor_id"));
        if (doctorId == null) { Web.showError(req, resp, 400, "Choose a doctor first."); return; }

        ApiResponse doctor = ApiClient.get(Config.doctorUrl() + "/api/doctors/" + doctorId);
        if (!doctor.isOk()) {
            Web.showError(req, resp, doctor);
            return;
        }

        String date = req.getParameter("date");
        String url = Config.doctorUrl() + "/api/doctors/" + doctorId + "/slots";
        if (Web.isDate(date)) url += "?date=" + Web.enc(date);
        ApiResponse slots = ApiClient.get(url);
        if (!slots.isOk()) {
            Web.showError(req, resp, slots);
            return;
        }

        Map<String, List<Map<String, Object>>> byDate = new LinkedHashMap<>();
        for (Map<String, Object> s : slots.list()) {
            byDate.computeIfAbsent(String.valueOf(s.get("slot_date")), k -> new ArrayList<>()).add(s);
        }
        req.setAttribute("doctor", doctor.map());
        req.setAttribute("slotsByDate", byDate);
        req.setAttribute("selectedDate", Web.isDate(date) ? date : "");
        req.getRequestDispatcher("/WEB-INF/views/slots.jsp").forward(req, resp);
    }
}
