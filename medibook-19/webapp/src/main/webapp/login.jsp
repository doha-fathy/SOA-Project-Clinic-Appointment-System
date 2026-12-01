<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ include file="/WEB-INF/jspf/header.jspf" %>
<section class="card narrow">
  <h1>Log in</h1>
  <c:if test="${param.registered == '1'}"><div class="alert ok">Account created. Log in to book an appointment</div></c:if>
  <c:if test="${param.loggedout == '1'}"><div class="alert ok">You have been logged out</div></c:if>
  <form method="post" action="${ctx}/login">
    <label for="email">Email</label>
    <input id="email" name="email" type="email" required autocomplete="email">
    <label for="password">Password</label>
    <input id="password" name="password" type="password" required autocomplete="current-password">
    <button class="btn" type="submit">Log in</button>
  </form>
  <p>New patient? <a href="${ctx}/register.jsp">Create an account</a></p>
</section>
<%@ include file="/WEB-INF/jspf/footer.jspf" %>
