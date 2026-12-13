<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ include file="/WEB-INF/jspf/header.jspf" %>
<h1><c:out value="${doctor.name}"/></h1>
<p class="lead"><c:out value="${doctor.specialty}"/> &middot; Room <c:out value="${doctor.room}"/> &middot;
  <fmt:formatNumber value="${doctor.consultation_fee}" minFractionDigits="2" maxFractionDigits="2" groupingUsed="false"/> EGP consultation</p>

<form class="filter" method="get" action="${ctx}/slots">
  <input type="hidden" name="doctor_id" value="${doctor.doctor_id}">
  <div>
    <label for="date">Show one day only</label>
    <input id="date" name="date" type="date" value="${selectedDate}">
  </div>
  <button class="btn" type="submit">Show</button>
  <a class="btn secondary small" href="${ctx}/slots?doctor_id=${doctor.doctor_id}">All days</a>
</form>

<c:choose>
  <c:when test="${empty slotsByDate}">
    <div class="alert warn">No free times for this doctor. Try another day or another doctor.</div>
  </c:when>
  <c:otherwise>
    <c:forEach var="entry" items="${slotsByDate}">
      <section class="date-group">
        <h2 class = "normal"><c:out value="${entry.key}"/></h2>
        <div class="slot-row">
          <c:forEach var="s" items="${entry.value}">
            <a class="slot" href="${ctx}/quote?doctor_id=${doctor.doctor_id}&amp;slot_id=${s.slot_id}"><c:out value="${s.start_time}"/></a>
          </c:forEach>
        </div>
      </section>
    </c:forEach>
  </c:otherwise>
</c:choose>
<p><a href="${ctx}/doctors">Back to doctors</a></p>
<%@ include file="/WEB-INF/jspf/footer.jspf" %>
