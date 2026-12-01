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

@WebServlet("/login")
public class LoginServlet extends HttpServlet {
    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws IOException {
        resp.sendRedirect(req.getContextPath() + "/login.jsp");
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        req.setCharacterEncoding("UTF-8");
        String email = req.getParameter("email") == null ? "" : req.getParameter("email").trim();
        String password = req.getParameter("password") == null ? "" : req.getParameter("password");
        if (email.isEmpty() || password.isEmpty()) {
            Web.showError(req, resp, 400, "Enter your email and password");
            return;
        }
        JsonObject body = new JsonObject();
        body.addProperty("email", email);
        body.addProperty("password", password);

        ApiResponse r = ApiClient.post(Config.patientUrl() + "/api/patients/login", body);
        if (!r.isOk()) {
            Web.showError(req, resp, r);
            return;
        }
        Object id = r.map().get("patient_id");
        if (!(id instanceof Number)) {
            Web.showError(req, resp, 502, "The Patient service sent an unexpected login reply");
            return;
        }
        HttpSession old = req.getSession(false);
        if (old != null) old.invalidate();
        HttpSession session = req.getSession(true);
        session.setAttribute("patient_id", ((Number) id).intValue());
        session.setAttribute("patient_name", String.valueOf(r.map().get("name")));
        resp.sendRedirect(req.getContextPath() + "/doctors");
    }
}
