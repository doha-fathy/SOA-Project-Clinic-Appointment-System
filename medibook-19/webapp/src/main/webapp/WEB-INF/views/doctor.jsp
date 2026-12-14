<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ include file="/WEB-INF/jspf/header.jspf" %>
<h1>Doctor dashboard</h1>
<p class="lead">Choose a doctor and a date to see that day's appointments</p>

<c:if test="${param.completed == '1'}"><div class="alert ok">The appointment was marked as completed</div></c:if>
<c:if test="${not empty formError}"><div class="alert warn"><c:out value="${formError}"/></div></c:if>

<form class="filter" method="get" action="${ctx}/doctor-dashboard">
  <div>
    <label for="doctor_id">Doctor</label>
    <select id="doctor_id" name="doctor_id" required>
      <option value="">Choose a doctor</option>
      <c:forEach var="d" items="${doctors}">
        <option value="${d.doctor_id}" ${d.doctor_id == selectedDoctorId ? 'selected' : ''}><c:out value="${d.name}"/> (<c:out value="${d.specialty}"/>)</option>
      </c:forEach>
    </select>
  </div>
  <div>
    <label for="date">Date</label>
    <input id="date" name="date" type="date" required value="${selectedDate}">
  </div>
  <button class="btn" type="submit">Show</button>
</form>

<c:if test="${searched}">
  <h2 class="normal"><c:out value="${selectedDoctor.name}"/> &middot; <c:out value="${selectedDate}"/></h2>
  <c:choose>
    <c:when test="${empty appointments}">
      <div class="alert warn">No appointments for this doctor on this date.</div>
    </c:when>
    <c:otherwise>
      <div class="scroll">
        <table>
          <thead>
            <tr>
              <th class="num">Number</th>
              <th>Patient</th>
              <th>Date</th>
              <th>Time</th>
              <th>Status</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            <c:forEach var="a" items="${appointments}">
              <tr>
                <td class="num"><c:out value="${a.appointment_id}"/></td>
                <td><c:out value="${a.patient_name}" default="-"/></td>
                <td><c:out value="${a.slot_date}" default="-"/></td>
                <td><c:out value="${a.start_time}" default="-"/></td>
                <td><span class="badge ${a.status}"><c:out value="${a.status}"/></span></td>
                <td class="actions">
                  <c:if test="${a.status == 'CONFIRMED'}">
                    <form class="inline" method="post" action="${ctx}/complete">
                      <input type="hidden" name="appointment_id" value="${a.appointment_id}">
                      <input type="hidden" name="doctor_id" value="${selectedDoctorId}">
                      <input type="hidden" name="date" value="${selectedDate}">
                      <button class="btn small" type="submit">Mark completed</button>
                    </form>
                  </c:if>
                </td>
              </tr>
            </c:forEach>
          </tbody>
        </table>
      </div>
    </c:otherwise>
  </c:choose>
</c:if>
<%@ include file="/WEB-INF/jspf/footer.jspf" %>
