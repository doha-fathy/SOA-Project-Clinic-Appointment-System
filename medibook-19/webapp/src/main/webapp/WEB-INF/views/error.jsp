<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ include file="/WEB-INF/jspf/header.jspf" %>
<section class="card narrow">
  <h1>Something went wrong</h1>
  <div class="alert bad"><c:out value="${errorMessage}" default="An unexpected problem occurred. Please try again."/></div>
  <a class="btn secondary" href="javascript:history.back()">Go back</a>
  <a class="btn" href="${ctx}/doctors">Back to doctors</a>
</section>
<%@ include file="/WEB-INF/jspf/footer.jspf" %>
