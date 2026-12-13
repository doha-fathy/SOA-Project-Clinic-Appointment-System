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

@WebServlet("/book")
public class BookServlet extends HttpServlet {
    private static final int MAX_REASON = 255;

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        req.setCharacterEncoding("UTF-8");
        Integer doctorId = Web.positiveInt(req.getParameter("doctor_id"));
        Integer slotId = Web.positiveInt(req.getParameter("slot_id"));
        String reason = req.getParameter("reason") == null ? "" : req.getParameter("reason").trim();
        if (doctorId == null || slotId == null) {
            Web.showError(req, resp, 400, "Choose a doctor and a time first.");
            return;
        }
        if (reason.isEmpty()) {
            Web.showError(req, resp, 400, "Please write the reason for your visit.");
            return;
        }
        if (reason.length() > MAX_REASON) {
            Web.showError(req, resp, 400, "The reason is too long (maximum " + MAX_REASON + " characters).");
            return;
        }

        JsonObject body = new JsonObject();
        body.addProperty("patient_id", Web.patientId(req));
        body.addProperty("doctor_id", doctorId);
        body.addProperty("slot_id", slotId);
        body.addProperty("reason", reason);

        ApiResponse r = ApiClient.post(Config.appointmentUrl() + "/api/appointments/book", body);
        if (r.getStatus() != 201) {
            Web.showError(req, resp, r);
            return;
        }
        req.getSession().setAttribute("lastBooking", r.map());
        resp.sendRedirect(req.getContextPath() + "/book");
    }

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        HttpSession session = req.getSession(false);
        Object booking = session == null ? null : session.getAttribute("lastBooking");
        if (booking == null) {
            resp.sendRedirect(req.getContextPath() + "/doctors");
            return;
        }
        req.setAttribute("booking", booking);
        req.getRequestDispatcher("/WEB-INF/views/confirmation.jsp").forward(req, resp);
    }
}
