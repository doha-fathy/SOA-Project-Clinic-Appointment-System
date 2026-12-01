package com.medibook.servlets;

import com.medibook.config.Config;
import com.medibook.util.ApiClient;
import com.medibook.util.ApiResponse;
import com.medibook.util.Web;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.*;

import java.io.IOException;
import java.util.List;
import java.util.Map;
import java.util.TreeSet;

@WebServlet("/doctors")
public class DoctorServlet extends HttpServlet {
    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        String specialty = req.getParameter("specialty");
        boolean filtered = specialty != null && !specialty.isBlank();

        ApiResponse all = ApiClient.get(Config.doctorUrl() + "/api/doctors");
        if (!all.isOk()) {
            Web.showError(req, resp, all);
            return;
        }
        List<Map<String, Object>> doctors = all.list();

        TreeSet<String> specialties = new TreeSet<>();
        for (Map<String, Object> d : doctors) specialties.add(String.valueOf(d.get("specialty")));

        if (filtered) {
            ApiResponse r = ApiClient.get(Config.doctorUrl() + "/api/doctors?specialty=" + Web.enc(specialty.trim()));
            if (!r.isOk()) {
                Web.showError(req, resp, r);
                return;
            }
            doctors = r.list();
        }
        req.setAttribute("doctors", doctors);
        req.setAttribute("specialties", specialties);
        req.setAttribute("selectedSpecialty", filtered ? specialty.trim() : "");
        req.getRequestDispatcher("/index.jsp").forward(req, resp);
    }
}
