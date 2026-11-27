import React, { useState, useEffect } from 'react';
import {
  Send,
  Check,
  CheckCheck,
  Phone,
  Video,
  MoreVertical,
  AlertTriangle,
  RefreshCw,
  Sparkles,
} from 'lucide-react';
import { apiClient } from '../../api/client';
import { MessageLog, FollowUp } from '../../types';

interface WhatsAppPhoneFrameProps {
  initialFollowUpId?: string;
  onPatientResponseReceived: () => void;
}

export const WhatsAppPhoneFrame: React.FC<WhatsAppPhoneFrameProps> = ({
  initialFollowUpId,
  onPatientResponseReceived,
}) => {
  const [messages, setMessages] = useState<MessageLog[]>([]);
  const [followups, setFollowups] = useState<FollowUp[]>([]);
  const [selectedFollowUpId, setSelectedFollowUpId] = useState<string>(initialFollowUpId || '');
  const [customInput, setCustomInput] = useState('');
  const [isSending, setIsSending] = useState(false);
  const [lastActionResult, setLastActionResult] = useState<any | null>(null);

  const fetchFollowUpsList = async () => {
    try {
      const flws = await apiClient.getFollowUps();
      setFollowups(flws);
      if (!selectedFollowUpId && flws.length > 0) {
        setSelectedFollowUpId(flws[0].id);
      }
    } catch (err) {
      console.error(err);
    }
  };

  const fetchMessagesForFollowUp = async (flwId: string) => {
    try {
      const msgs = await apiClient.getSimulatorMessages(flwId);
      setMessages(msgs);
    } catch (err) {
      console.error(err);
    }
  };

  useEffect(() => {
    fetchFollowUpsList();
  }, []);

  useEffect(() => {
    if (selectedFollowUpId) {
      fetchMessagesForFollowUp(selectedFollowUpId);
    }
  }, [selectedFollowUpId]);

  const activeFollowUp = followups.find((f) => f.id === selectedFollowUpId);

  const handleSimulateReply = async (actionText: string) => {
    if (!selectedFollowUpId) return;
    setIsSending(true);
    try {
      const activeMsgId = messages.length > 0 ? messages[0].id : undefined;
      const result = await apiClient.sendSimulatedResponse({
        follow_up_id: selectedFollowUpId,
        action_text: actionText,
        message_log_id: activeMsgId,
      });
      setLastActionResult(result);
      setCustomInput('');
      fetchMessagesForFollowUp(selectedFollowUpId);
      onPatientResponseReceived();
    } catch (err) {
      console.error(err);
      alert('Failed to send simulated patient response');
    } finally {
      setIsSending(false);
    }
  };

  const handleToggleDeliveryStatus = async (msgId: string, currentStatus: string) => {
    const nextStatus = currentStatus === 'DELIVERED' ? 'FAILED' : 'DELIVERED';
    try {
      await apiClient.toggleMessageDeliveryStatus(msgId, nextStatus);
      fetchMessagesForFollowUp(selectedFollowUpId);
    } catch (err) {
      console.error(err);
    }
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
      {/* Follow-up Selector & Controls (Left 5 Cols) */}
      <div className="lg:col-span-5 space-y-4">
        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-xs">
          <h3 className="text-base font-bold text-slate-900 mb-1">
            WhatsApp Simulation Sandbox
          </h3>
          <p className="text-xs text-slate-500 mb-4">
            Simulate real patient replies without needing paid Meta WhatsApp Business API credentials.
          </p>

          <label className="block text-xs font-bold text-slate-700 mb-1">
            Select Active Patient Follow-up:
          </label>
          <select
            value={selectedFollowUpId}
            onChange={(e) => setSelectedFollowUpId(e.target.value)}
            className="w-full bg-slate-50 border border-slate-200 text-xs font-semibold text-slate-800 py-2.5 px-3 rounded-xl focus:outline-none focus:ring-2 focus:ring-brand-500"
          >
            {followups.map((f) => (
              <option key={f.id} value={f.id}>
                {f.patient_name} — {f.doctor_name} ({f.department}) [{f.status}]
              </option>
            ))}
          </select>

          {activeFollowUp && (
            <div className="mt-4 p-3 bg-slate-50 rounded-xl border border-slate-200 text-xs space-y-1.5">
              <div className="flex justify-between">
                <span className="text-slate-500">Patient:</span>
                <span className="font-bold text-slate-900">{activeFollowUp.patient_name}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Mobile Phone:</span>
                <span className="font-mono text-slate-800">{activeFollowUp.patient_phone}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Current Status:</span>
                <span className="font-bold text-brand-700">{activeFollowUp.status}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Prescribed Date:</span>
                <span className="font-medium text-slate-800">
                  {activeFollowUp.prescribed_followup_date}
                </span>
              </div>
            </div>
          )}
        </div>

        {/* Action Result Box */}
        {lastActionResult && (
          <div className="bg-emerald-50 border border-emerald-200 rounded-2xl p-4 text-xs animate-fade-in">
            <div className="flex items-center text-emerald-800 font-bold mb-1">
              <Sparkles className="w-4 h-4 mr-1 text-emerald-600" />
              <span>Automated Backend Transition:</span>
            </div>
            <div className="text-emerald-700 space-y-1">
              <div>
                Response: <span className="font-mono font-bold">{lastActionResult.response_type}</span>
              </div>
              <div>
                FollowUp Status: <span className="font-mono font-bold">{lastActionResult.new_status}</span>
              </div>
              <div>
                Manual Call Avoided:{' '}
                <span className="font-bold">
                  {lastActionResult.manual_call_avoided ? 'YES (+1 saved)' : 'NO'}
                </span>
              </div>
              <div className="italic text-[11px] pt-1">{lastActionResult.action_summary}</div>
            </div>
          </div>
        )}

        {/* Quick Test Instructions */}
        <div className="bg-sky-50 border border-sky-200 rounded-2xl p-4 text-xs text-sky-900 space-y-2">
          <span className="font-bold block">Testing Instructions:</span>
          <p>
            1. Click <b>"1 - I will visit"</b> to see the follow-up automatically confirm and increment <b>Manual Calls Avoided</b>.
          </p>
          <p>
            2. Click <b>"2 - Please call me"</b> or <b>"3 - Reschedule"</b> to immediately create an open ticket in the <b>Callback Desk</b>.
          </p>
          <p>
            3. Click <b>"STOP"</b> to test patient opt-out and verify all future reminders are suppressed.
          </p>
        </div>
      </div>

      {/* WhatsApp Phone Mockup (Right 7 Cols) */}
      <div className="lg:col-span-7 flex justify-center">
        <div className="w-[360px] h-[640px] bg-slate-900 rounded-[44px] p-3 shadow-2xl border-4 border-slate-700 flex flex-col relative overflow-hidden">
          {/* iPhone Notch */}
          <div className="w-36 h-4 bg-slate-900 rounded-b-xl mx-auto absolute top-3 left-1/2 -translate-x-1/2 z-30"></div>

          {/* WhatsApp Header */}
          <div className="bg-[#075E54] text-white pt-6 pb-2.5 px-3 rounded-t-[32px] flex items-center justify-between z-20 shadow-xs">
            <div className="flex items-center space-x-2">
              <div className="w-8 h-8 rounded-full bg-white/20 flex items-center justify-center font-bold text-xs">
                🏥
              </div>
              <div>
                <div className="text-xs font-bold leading-tight">City Care Hospital</div>
                <div className="text-[10px] text-emerald-200">Verified Business Account</div>
              </div>
            </div>
            <div className="flex items-center space-x-2.5 text-white/90">
              <Phone className="w-3.5 h-3.5" />
              <Video className="w-3.5 h-3.5" />
              <MoreVertical className="w-3.5 h-3.5" />
            </div>
          </div>

          {/* Chat Background & Message Bubbles */}
          <div className="flex-1 bg-[#EFEAE2] p-3 overflow-y-auto space-y-3 text-xs relative">
            <div className="text-center my-2">
              <span className="bg-white/80 backdrop-blur-xs text-[10px] text-slate-500 px-2 py-0.5 rounded-md shadow-xs">
                TODAY
              </span>
            </div>

            {messages.length === 0 ? (
              <div className="p-4 bg-white/90 rounded-xl text-center text-slate-500 text-xs shadow-xs my-8">
                No reminders sent to this patient yet. Click <b>"Run Scheduler Now"</b> in the top bar to evaluate due dates.
              </div>
            ) : (
              messages.map((m) => (
                <div key={m.id} className="space-y-1">
                  {/* Hospital Outgoing Bubble */}
                  <div className="max-w-[88%] bg-white rounded-xl rounded-tl-none p-3 shadow-xs text-slate-800 leading-relaxed text-[11px] whitespace-pre-line border border-slate-100">
                    {m.message_content}
                    <div className="flex items-center justify-end space-x-1 mt-1.5 text-[9px] text-slate-400">
                      <span>{new Date(m.sent_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
                      {m.delivery_status === 'DELIVERED' ? (
                        <CheckCheck className="w-3.5 h-3.5 text-sky-500" />
                      ) : m.delivery_status === 'FAILED' ? (
                        <AlertTriangle className="w-3 h-3 text-rose-500" />
                      ) : (
                        <Check className="w-3 h-3 text-slate-400" />
                      )}
                    </div>
                  </div>

                  {/* Delivery Status Toggle (Testing Tool) */}
                  <div className="flex justify-start">
                    <button
                      onClick={() => handleToggleDeliveryStatus(m.id, m.delivery_status)}
                      className="text-[10px] text-slate-500 hover:text-slate-800 underline pl-1"
                    >
                      Status: {m.delivery_status} (Click to toggle simulated failure)
                    </button>
                  </div>
                </div>
              ))
            )}

            {/* Simulated Patient Response Quick Reply Buttons */}
            <div className="pt-2 space-y-1.5">
              <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500 block">
                Simulated Patient Quick Replies:
              </span>
              <div className="grid grid-cols-2 gap-1.5">
                <button
                  onClick={() => handleSimulateReply('1')}
                  disabled={isSending}
                  className="bg-emerald-600 hover:bg-emerald-700 text-white font-bold py-1.5 px-2 rounded-lg text-[11px] shadow-xs transition-colors"
                >
                  1 - I will visit
                </button>
                <button
                  onClick={() => handleSimulateReply('2')}
                  disabled={isSending}
                  className="bg-amber-600 hover:bg-amber-700 text-white font-bold py-1.5 px-2 rounded-lg text-[11px] shadow-xs transition-colors"
                >
                  2 - Please call me
                </button>
                <button
                  onClick={() => handleSimulateReply('3')}
                  disabled={isSending}
                  className="bg-purple-600 hover:bg-purple-700 text-white font-bold py-1.5 px-2 rounded-lg text-[11px] shadow-xs transition-colors"
                >
                  3 - Reschedule
                </button>
                <button
                  onClick={() => handleSimulateReply('4')}
                  disabled={isSending}
                  className="bg-blue-600 hover:bg-blue-700 text-white font-bold py-1.5 px-2 rounded-lg text-[11px] shadow-xs transition-colors"
                >
                  4 - Already visited
                </button>
              </div>
              <button
                onClick={() => handleSimulateReply('STOP')}
                disabled={isSending}
                className="w-full bg-rose-100 hover:bg-rose-200 text-rose-800 font-bold py-1 px-2 rounded-lg text-[10px] transition-colors"
              >
                Reply STOP (Unsubscribe / Opt-Out)
              </button>
            </div>
          </div>

          {/* Custom Message Input Bar */}
          <div className="bg-[#F0F2F5] p-2 rounded-b-[32px] flex items-center space-x-2">
            <input
              type="text"
              value={customInput}
              onChange={(e) => setCustomInput(e.target.value)}
              placeholder="Type message as patient..."
              onKeyDown={(e) => {
                if (e.key === 'Enter' && customInput.trim()) {
                  handleSimulateReply(customInput.trim());
                }
              }}
              className="flex-1 bg-white border border-slate-200 rounded-full px-3 py-1.5 text-xs focus:outline-none focus:ring-1 focus:ring-[#075E54]"
            />
            <button
              onClick={() => {
                if (customInput.trim()) handleSimulateReply(customInput.trim());
              }}
              disabled={isSending || !customInput.trim()}
              className="w-8 h-8 bg-[#075E54] text-white rounded-full flex items-center justify-center hover:bg-[#064e46] transition-colors disabled:opacity-40"
            >
              <Send className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
