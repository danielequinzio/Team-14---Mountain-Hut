import React, { useId } from "react";
import { newMember } from "./partyUtils";
import "./PartyFields.css";

// The form for the party of a hike (MH-23): an optional party size and a list of the
// members the hiker already knows. It is used when registering a hike and when the
// party is edited later. The parent keeps the values: `party` is { size, members }.
export default function PartyFields({ party, onChange, disabled = false }) {
  const baseId = useId();

  function changeSize(size) {
    onChange({ ...party, size });
  }

  function changeMember(key, field, value) {
    onChange({
      ...party,
      members: party.members.map((member) =>
        member.key === key ? { ...member, [field]: value } : member
      ),
    });
  }

  function addMember() {
    onChange({ ...party, members: [...party.members, newMember()] });
  }

  function removeMember(key) {
    onChange({ ...party, members: party.members.filter((member) => member.key !== key) });
  }

  return (
    <div className="pf">
      <div className="pf-field pf-size">
        <label htmlFor={`${baseId}-size`}>Total number of people, including you</label>
        <input
          id={`${baseId}-size`}
          type="number"
          inputMode="numeric"
          min="1"
          step="1"
          placeholder="e.g. 4"
          value={party.size}
          onChange={(event) => changeSize(event.target.value)}
          disabled={disabled}
        />
        <small>Optional. Leave it empty if you do not know yet.</small>
      </div>

      <div className="pf-members">
        <div className="pf-members-head">
          <strong>Members you already know</strong>
          <small>Optional. Add only the people you know now, you can update this until the hike starts.</small>
        </div>

        {party.members.length === 0 && <p className="pf-empty">No members added.</p>}

        {party.members.map((member, index) => (
          <fieldset className="pf-member" key={member.key} disabled={disabled}>
            <legend>Member {index + 1}</legend>
            <div className="pf-field">
              <label htmlFor={`${baseId}-${member.key}-name`}>Name</label>
              <input
                id={`${baseId}-${member.key}-name`}
                value={member.name}
                maxLength={80}
                autoComplete="off"
                onChange={(event) => changeMember(member.key, "name", event.target.value)}
              />
            </div>
            <div className="pf-field">
              <label htmlFor={`${baseId}-${member.key}-surname`}>Surname</label>
              <input
                id={`${baseId}-${member.key}-surname`}
                value={member.surname}
                maxLength={80}
                autoComplete="off"
                onChange={(event) => changeMember(member.key, "surname", event.target.value)}
              />
            </div>
            <div className="pf-field">
              <label htmlFor={`${baseId}-${member.key}-phone`}>Phone (optional)</label>
              <input
                id={`${baseId}-${member.key}-phone`}
                type="tel"
                value={member.phone}
                maxLength={30}
                autoComplete="off"
                onChange={(event) => changeMember(member.key, "phone", event.target.value)}
              />
            </div>
            <button
              type="button"
              className="pf-button pf-remove"
              onClick={() => removeMember(member.key)}
            >
              Remove
            </button>
          </fieldset>
        ))}

        <button type="button" className="pf-button pf-add" onClick={addMember} disabled={disabled}>
          + Add a member
        </button>
      </div>
    </div>
  );
}

// The party of a hike as text, for the hike cards: size and members (read only).
export function PartySummary({ hike }) {
  const members = Array.isArray(hike.party_members) ? hike.party_members : [];
  return (
    <div className="pf-summary">
      <p className="pf-summary-size">
        Party size{" "}
        <strong>{hike.party_size ? hike.party_size : "not specified"}</strong>
      </p>
      {members.length > 0 ? (
        <ul className="pf-summary-list">
          {members.map((member) => (
            <li key={member.id}>
              <span>
                {member.name} {member.surname}
              </span>
              {member.phone_number && <small>{member.phone_number}</small>}
            </li>
          ))}
        </ul>
      ) : (
        <p className="pf-summary-empty">No members added yet.</p>
      )}
    </div>
  );
}
