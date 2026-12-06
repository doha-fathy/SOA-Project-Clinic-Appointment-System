<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%
    if (request.getAttribute("doctors") == null) {
        request.getRequestDispatcher("/doctors").forward(request, response);
        return;
    }
%>
<%@ include file="/WEB-INF/jspf/header.jspf" %>
<h1>Find a doctor</h1>
<p class="lead">Choose a doctor to see the times they have free</p>

<form class="filter" method="get" action="${ctx}/doctors">
  <div>
    <label for="specialty">Specialty</label>
    <select id="specialty" name="specialty">
      <option value="">All specialties</option>
      <c:forEach var="sp" items="${specialties}">
        <option value="${sp}" ${sp == selectedSpecialty ? 'selected' : ''}><c:out value="${sp}"/></option>
      </c:forEach>
    </select>
  </div>
  <button class="btn" type="submit">Filter</button>
</form>

<c:choose>
  <c:when test="${empty doctors}">
    <div class="alert warn">No doctors found for this specialty. Try another one</div>
  </c:when>
  <c:otherwise>
    <ul class="doctor-list">
      <c:forEach var="d" items="${doctors}">
        <li>
          <div class="info">
            <div class="name"><c:out value="${d.name}"/></div>
            <div class="meta"><c:out value="${d.specialty}"/> &middot; Room <c:out value="${d.room}"/></div>
          </div>
          <div class="fee"><fmt:formatNumber value="${d.consultation_fee}" minFractionDigits="2" maxFractionDigits="2" groupingUsed="false"/> EGP</div>
          <a class="btn small" href="${ctx}/slots?doctor_id=${d.doctor_id}">See free times</a>
        </li>
      </c:forEach>
    </ul>
  </c:otherwise>
</c:choose>
<%@ include file="/WEB-INF/jspf/footer.jspf" %>
