package com.medibook.servlets;

import com.google.gson.JsonObject;
import com.medibook.config.Config;
import com.medibook.util.ApiClient;
import com.medibook.util.ApiResponse;
import com.medibook.util.Web;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.*;

import java.io.IOException;

@WebServlet("/complete")
public class CompleteServlet extends HttpServlet {
    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws IOException {
        resp.sendRedirect(req.getContextPath() + "/doctor-dashboard");
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        Integer id = Web.positiveInt(req.getParameter("appointment_id"));
        Integer doctorId = Web.positiveInt(req.getParameter("doctor_id"));
        String date = req.getParameter("date");
        if (id == null || doctorId == null || !Web.isDate(date)) {
            Web.showError(req, resp, 400, "Choose an appointment, a doctor and a date first.");
            return;
        }

        ApiResponse r = ApiClient.put(Config.appointmentUrl() + "/api/appointments/" + id + "/complete", new JsonObject());
        if (!r.isOk()) {
            Web.showError(req, resp, r);
            return;
        }
        resp.sendRedirect(req.getContextPath() + "/doctor-dashboard?doctor_id=" + doctorId
                + "&date=" + Web.enc(date) + "&completed=1");
    }
}
