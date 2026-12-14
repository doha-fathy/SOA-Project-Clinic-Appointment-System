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

/** Cancels one of the logged-in patient's appointments, then redirects back to the list. */
@WebServlet("/cancel")
public class CancelServlet extends HttpServlet {
    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws IOException {
        resp.sendRedirect(req.getContextPath() + "/my-appointments");
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        Integer id = Web.positiveInt(req.getParameter("appointment_id"));
        if (id == null) {
            Web.showError(req, resp, 400, "Choose an appointment first.");
            return;
        }
        if (Web.loadOwnAppointment(req, resp, id) == null) return;

        ApiResponse r = ApiClient.put(Config.appointmentUrl() + "/api/appointments/" + id + "/cancel", new JsonObject());
        if (!r.isOk()) {
            Web.showError(req, resp, r);
            return;
        }
        resp.sendRedirect(req.getContextPath() + "/my-appointments?cancelled=1");
    }
}
