<%@ page contentType="text/html;charset=UTF-8" language="java" %>
    <%@ include file="/WEB-INF/jspf/header.jspf" %>
        <section class="card narrow">
            <h1>Create an account</h1>
            <form method="post" action="${ctx}/register">
                <label for="name">Full name</label>
                <input id="name" name="name" type="text" required maxlength="100" autocomplete="name">

                <label for="email">Email</label>
                <input id="email" name="email" type="email" required maxlength="100" autocomplete="email">

                <label for="phone">Mobile number</label>
                <input id="phone" name="phone" type="tel" required pattern="01[0125][0-9]{8}" maxlength="11"
                    inputmode="numeric">
                <p class="hint">11 digits and starting with 01</p>

                <label for="password">Password</label>
                <input id="password" name="password" type="password" required minlength="6" autocomplete="new-password">
                <p class="hint">At least 6 characters</p>

                <label for="plan">Insurance plan</label>
                <select id="plan" name="insurance_plan_code">
                    <option value="">No insurance</option>
                    <option value="BASIC">BASIC</option>
                    <option value="GOLD">GOLD</option>
                    <option value="STAFF">STAFF</option>
                </select>
                <button class="btn" type="submit">Create account</button>
            </form>
            <p>Already registered? <a href="${ctx}/login.jsp">Log in</a></p>
        </section>
        <%@ include file="/WEB-INF/jspf/footer.jspf" %>